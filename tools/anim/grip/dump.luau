--!strict
-- The arm poses of every held type for tools/anim/grip/sheet.py: what the game shows (rest, combat stance, the blows of
-- the basic attack, skill events) through Logic/HandFit and Logic/TwoHands, as joint angles, and where the weapon sits.
-- Usage: lune run tools/anim/grip/dump.luau <out.json> [skills]
-- `skills`: instead, every skill of each class at the moment it lands, with the weapons the class may hold.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local AttackMotions: any = require("../../../src/shared/Data/AttackMotions")
local CharacterLife: any = require("../../../src/shared/Data/CharacterLife")
local HandFit = require("../../../src/shared/Logic/HandFit")
local OutfitsB: any = require("../../../src/shared/Data/OutfitsB")
local SkillMotions: any = require("../../../src/shared/Data/SkillMotions")
local SkillPose: any = require("../../../src/shared/Logic/SkillPose")
local Skills: any = require("../../../src/shared/Data/Skills")
local TwoHands = require("../../../src/shared/Logic/TwoHands")
local WeaponLooks = require("../../../src/shared/Data/WeaponLooks")
local WeaponMount = require("../../../src/shared/Logic/WeaponMount")

local A = OutfitsB.attachments
local function off(part: string, from: string, to: string): { number }
	local a, b = A[part][from], A[part][to]
	return { b[1] - a[1], b[2] - a[2], b[3] - a[3] }
end
local function armOf(side: string): TwoHands.Arm
	local wrist = A[side .. "Hand"][side .. "WristRigAttachment"]
	local size = OutfitsB.parts[side .. "Hand"].size
	return {
		shoulder = A.UpperTorso[side .. "ShoulderRigAttachment"],
		elbow = off(side .. "UpperArm", side .. "ShoulderRigAttachment", side .. "ElbowRigAttachment"),
		wrist = off(side .. "LowerArm", side .. "ElbowRigAttachment", side .. "WristRigAttachment"),
		palm = { 0, -(wrist[2] + size[2] / 2) / 2, 0 },
	}
end
local ARMS = { r = armOf("Right"), l = armOf("Left") }

type Pose = { [string]: { number } }

local jobs = {}
local function side(kind: string): any
	local mount = WeaponLooks.MOUNTS[kind]
	local x, y, z = WeaponMount.basis(mount)
	local asset = WeaponLooks.assets[kind .. "_10"]
	return {
		kind = kind,
		basis = { x, y, z },
		at = mount.at or { 0, 0, 0 },
		tilt = mount.tilt or { 0, 0, 0 },
		fist = mount.fist or 0,
		on = mount.on,
		hand = (WeaponLooks.get(kind) :: any).hand,
		length = asset.length,
		grip = asset.grip,
	}
end

local ORDER = {
	{ "sword1h", "shield" },
	{ "saber1h" },
	{ "axe1h", "shield" },
	{ "mace1h", "tome" },
	{ "flail1h", "relic" },
	{ "scepter", "tome" },
	{ "wand", "orb" },
	{ "sword2h" },
	{ "axe2h" },
	{ "hammer2h" },
	{ "spear2h" },
	{ "staff" },
	{ "runestaff" },
	{ "holystaff" },
	{ "shortbow", "quiver" },
	{ "bow", "quiver" },
	{ "longbow", "quiver" },
	{ "crossbow", "quiver" },
	{ "heavycrossbow", "quiver" },
}
for _, pair in ORDER do
	local weapon, offhand = pair[1], pair[2]
	local motion = AttackMotions.byWeapon[weapon]
	local line = HandFit.attackLine(motion)
	local shots = {}
	local function shot(name: string, pose: Pose, native: boolean?)
		local fitted = TwoHands.fit(pose, weapon, ARMS, if native then nil else line)
		table.insert(shots, { name = name, old = pose, new = fitted })
	end
	local rest = WeaponLooks.hold(weapon, offhand) or {}
	shot("spoczynek", rest, true)
	local stance = table.clone(CharacterLife.STANCES[CharacterLife.FAMILY[weapon]])
	if offhand == "shield" then
		for j, a in (CharacterLife.SHIELD or {}) do
			stance[j] = a
		end
	end
	shot("postawa", stance, true)
	for i, step in AttackMotions.motions[motion].steps do
		for _, k in { "windup", "pass", "strike" } do
			if step.poses[k] and (i == 1 or k ~= "windup") then
				local pose = table.clone(step.poses[k])
				for j, a in rest do
					pose[j] = pose[j] or a
				end
				shot(`cios {i} {k}`, pose)
			end
		end
	end
	table.insert(jobs, { weapon = side(weapon), offhand = if offhand then side(offhand) else nil, shots = shots })
end
if process.args[2] == "skills" then
	table.clear(jobs)
	for _, set in
		{
			{ "Warrior", "sword1h", "shield" },
			{ "Warrior", "sword2h" },
			{ "Warrior", "hammer2h" },
			{ "Warrior", "spear2h" },
			{ "Cleric", "mace1h", "tome" },
			{ "Cleric", "holystaff" },
			{ "Mage", "staff" },
			{ "Mage", "wand", "orb" },
			{ "Hunter", "bow", "quiver" },
			{ "Hunter", "crossbow", "quiver" },
		}
	do
		local class, weapon, offhand = set[1], set[2], set[3]
		local rest = WeaponLooks.hold(weapon, offhand) or {}
		local shots = {}
		for _, def in Skills.byClass[class] do
			local base = SkillMotions.get(def.id)
			if base then
				local motion = SkillPose.pick(base, { weapon = AttackMotions.byWeapon[weapon] })
				local pose = table.clone((SkillPose.sample(motion, SkillMotions.hitDelay(def.id) or 0.3)))
				for j, a in rest do
					pose[j] = pose[j] or a
				end
				local fitted = TwoHands.fit(pose, weapon, ARMS, HandFit.skillLine(class), 1)
				table.insert(shots, { name = def.id, old = pose, new = fitted })
			end
		end
		table.insert(jobs, { weapon = side(weapon), offhand = if offhand then side(offhand) else nil, shots = shots })
	end
end
fs.writeFile(process.args[1], serde.encode("json", jobs))

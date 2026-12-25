--!strict
-- 2026-12-25: weapons sit in the fist (Logic/HandFit) and two-handed ones in both (Logic/TwoHands) whatever the pose.

local AttackMotions = require("../src/shared/Data/AttackMotions")
local CharacterLife = require("../src/shared/Data/CharacterLife")
local HandFit = require("../src/shared/Logic/HandFit")
local OutfitsB = require("../src/shared/Data/OutfitsB") :: any
local TwoHands = require("../src/shared/Logic/TwoHands")
local WeaponLooks = require("../src/shared/Data/WeaponLooks")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- Body B's arms, as Util/ArmFrames reads them from the character.
local A = OutfitsB.attachments
local function armOf(side: string): TwoHands.Arm
	local function off(part: string, from: string, to: string): { number }
		local a, b = A[part][`{side}{from}RigAttachment`], A[part][`{side}{to}RigAttachment`]
		return { b[1] - a[1], b[2] - a[2], b[3] - a[3] }
	end
	local wrist = A[`{side}Hand`][`{side}WristRigAttachment`]
	return {
		shoulder = A.UpperTorso[`{side}ShoulderRigAttachment`],
		elbow = off(`{side}UpperArm`, "Shoulder", "Elbow"),
		wrist = off(`{side}LowerArm`, "Elbow", "Wrist"),
		palm = { 0, -(wrist[2] + OutfitsB.parts[`{side}Hand`].size[2] / 2) / 2, 0 },
	}
end
local ARMS: TwoHands.Arms = { r = armOf("Right"), l = armOf("Left") }

-- The weapon's length axis in the forearm's frame for the fitted wrist angles `a`.
local function points(itemType: string, a: { number }): { number }
	local mount = WeaponLooks.MOUNTS[itemType]
	local m = HandFit.mul(HandFit.fromAngles(a), HandFit.fromAngles({ mount.fist :: number }))
	local c = if mount.y == "+Y" then 2 else 3
	local k = if c == 2 then 1 else -1
	return { m[c] * k, m[c + 3] * k, m[c + 6] * k }
end

-- What the pose's own angles point: the hand's +Y or -Z.
local function meant(line: string, a: { number }): { number }
	local m = HandFit.fromAngles(a)
	if line == "up" then
		return { m[2], m[5], m[8] }
	end
	return { -m[3], -m[6], -m[9] }
end

local function angle(a: { number }, b: { number }): number
	return math.deg(math.acos(math.clamp(a[1] * b[1] + a[2] * b[2] + a[3] * b[3], -1, 1)))
end

-- How far the hand bends from the forearm.
local function bend(a: { number }): number
	return math.deg(math.acos(math.clamp(HandFit.fromAngles(a)[5], -1, 1)))
end

describe("HandFit: the hand round the handle", function()
	it("the weapon points where the pose says, for every held type and both ways poses are written", function()
		for itemType in WeaponLooks.list do
			if HandFit.joint(itemType) then
				for _, line in { "up", "out" } do
					for _, a in { { -70, 0, 0 }, { -45, 20, 0 }, { -60, -15, 10 } } do
						local fitted = HandFit.wrist(itemType, a, 1, line :: any)
						if bend(fitted) < 59.5 then -- a wrist at its limit lets the shaft give way
							local off = angle(points(itemType, fitted), meant(line, a))
							if off > 0.5 then
								error(
									`{itemType} ({line}, {a[1]} {a[2]} {a[3]}): {off} degrees off, bend {bend(fitted)}`
								)
							end
						end
					end
				end
			end
		end
	end)

	it("no share of the pose, no change; an off-hand has no wrist to fit", function()
		local a = { -30, 5, 0 }
		expect(HandFit.wrist("staff", a, 0)[1]).toBe(-30)
		expect(HandFit.joint("shield")).toBeNil()
		expect(HandFit.joint("quiver")).toBeNil()
		expect(HandFit.joint("longbow")).toBe("lWrist")
	end)

	it("the hand never bends unnaturally in a rest grip or a stance", function()
		for itemType in WeaponLooks.list do
			local joint = HandFit.joint(itemType)
			if joint then
				local rest = WeaponLooks.hold(itemType) :: any
				local stance = CharacterLife.STANCES[CharacterLife.FAMILY[itemType]] :: any
				for _, pose in { rest, stance } do
					if pose[joint] then
						expect(bend(HandFit.wrist(itemType, pose[joint])) <= 80).toBe(true)
					end
				end
			end
		end
	end)

	it("restIn tells the same hold in the other line", function()
		local rest = WeaponLooks.hold("holystaff") :: any
		local out = HandFit.restIn(rest, "holystaff", "out")
		local a = points("holystaff", HandFit.wrist("holystaff", rest.rWrist))
		local b = points("holystaff", HandFit.wrist("holystaff", out.rWrist, 1, "out"))
		expect(angle(a, b) < 0.5).toBe(true)
	end)
end)

describe("TwoHands: the other hand on the weapon", function()
	-- The palm of `side` and its hand frame in a pose.
	local function palmOf(pose: any, side: string): ({ number }, { number })
		local function m(joint: string): { number }
			return HandFit.fromAngles(pose[side .. joint] or {})
		end
		return TwoHands.palm((ARMS :: any)[side], m("Shoulder"), m("Elbow"), m("Wrist"))
	end

	local function check(itemType: string, pose: any, line: HandFit.Line?)
		local mount = WeaponLooks.MOUNTS[itemType]
		local joint = HandFit.joint(itemType) :: string
		local holder = string.sub(joint, 1, 1)
		local fitted = TwoHands.fit(pose, itemType, ARMS, line)
		local palm, hand = palmOf(fitted, holder)
		local free = palmOf(fitted, if holder == "r" then "l" else "r")
		local f = math.rad(mount.fist :: number)
		local k = mount.second :: number
		local miss = 0
		for i = 1, 3 do
			local shaft = hand[i * 3 - 1] * math.sin(f) - hand[i * 3] * math.cos(f)
			miss += (palm[i] + shaft * k - free[i]) ^ 2
		end
		if math.sqrt(miss) > 0.2 then
			error(`{itemType}: the other hand is {math.sqrt(miss)} studs off the handle`)
		end
	end

	it("both fists close on every two-handed weapon at rest, in the stance and in the blows", function()
		for _, itemType in { "sword2h", "axe2h", "hammer2h", "spear2h" } do
			check(itemType, WeaponLooks.hold(itemType))
			check(itemType, CharacterLife.STANCES[CharacterLife.FAMILY[itemType]])
			local motion = AttackMotions.byWeapon[itemType]
			local pass = (AttackMotions.motions :: any)[motion].steps[1].poses.pass
			check(itemType, pass, HandFit.attackLine(motion))
		end
	end)

	it("a one-handed weapon leaves the other arm alone", function()
		local pose = WeaponLooks.hold("sword1h", "shield") :: any
		local fitted = TwoHands.fit(pose, "sword1h", ARMS)
		expect(fitted.lShoulder).toBe(pose.lShoulder)
		expect(TwoHands.solve("sword1h", ARMS, function()
			return HandFit.fromAngles({})
		end, 0)).toBeNil()
	end)
end)

describe("WeaponLooks.hold", function()
	it("the weapon's arm and the off-hand's together; the back asks for nothing", function()
		local pose = WeaponLooks.hold("mace1h", "tome") :: any
		expect(pose.rElbow).toBe(WeaponLooks.REST_POSES.ready.rElbow)
		expect(pose.lElbow).toBe(WeaponLooks.REST_POSES.carried.lElbow)
		expect(WeaponLooks.hold("longbow", "quiver")).toBe(WeaponLooks.REST_POSES.bow)
		expect(WeaponLooks.hold(nil, nil)).toBeNil()
	end)
end)

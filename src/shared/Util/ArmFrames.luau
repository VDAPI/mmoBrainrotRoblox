--!strict
-- The arms of an R15 figure as Logic/TwoHands measures them (from the rig attachments, so a Motor6D body, the avatar
-- joint upgrade and a still copy read alike), and the palm every held thing is welded to (Util/WeaponBuild, the
-- pickaxe, the fishing rod).

local TwoHands = require("../Logic/TwoHands")

local ArmFrames = {}

local function rigPoint(part: Instance?, name: string): Vector3?
	local point = part and part:FindFirstChild(name)
	return if point and point:IsA("Attachment") then point.Position else nil
end

-- The middle of the fist in the hand's frame. The wrist joint sits inside the hand part (body B: the part is taller
-- than the hand one sees), so the palm is half way from the joint to the knuckles; a hand without the joint's
-- attachment (a stand-in, an R6 arm) is held at its lower end.
function ArmFrames.palm(hand: BasePart): Vector3
	local side = if string.sub(hand.Name, 1, 4) == "Left" then "Left" else "Right"
	local wrist = rigPoint(hand, `{side}WristRigAttachment`)
	local low = -hand.Size.Y / 2
	if wrist then
		return Vector3.new(wrist.X, (wrist.Y + low) / 2, wrist.Z)
	end
	return if string.find(hand.Name, "Arm", 1, true) then Vector3.new(0, low + 0.3, 0) else Vector3.zero
end

local function armOf(model: Model, side: string): TwoHands.Arm?
	local hand = model:FindFirstChild(`{side}Hand`)
	if not hand or not hand:IsA("BasePart") then
		return nil
	end
	local upper, lower = model:FindFirstChild(`{side}UpperArm`), model:FindFirstChild(`{side}LowerArm`)
	local shoulder = rigPoint(model:FindFirstChild("UpperTorso"), `{side}ShoulderRigAttachment`)
	local upperTop, upperEnd =
		rigPoint(upper, `{side}ShoulderRigAttachment`), rigPoint(upper, `{side}ElbowRigAttachment`)
	local lowerTop, lowerEnd = rigPoint(lower, `{side}ElbowRigAttachment`), rigPoint(lower, `{side}WristRigAttachment`)
	local wrist = rigPoint(hand, `{side}WristRigAttachment`)
	if not shoulder or not upperTop or not upperEnd or not lowerTop or not lowerEnd or not wrist then
		return nil
	end
	local function list(v: Vector3): { number }
		return { v.X, v.Y, v.Z }
	end
	return {
		shoulder = list(shoulder),
		elbow = list(upperEnd - upperTop),
		wrist = list(lowerEnd - lowerTop),
		palm = list(ArmFrames.palm(hand) - wrist),
	}
end

-- Both arms of `model`, nil on a body without them (R6).
function ArmFrames.of(model: Model): TwoHands.Arms?
	local r, l = armOf(model, "Right"), armOf(model, "Left")
	return if r and l then { r = r, l = l } else nil
end

return ArmFrames

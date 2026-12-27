--!strict
-- How a preview figure stands on its dais (owner 2026-12-27, the wardrobe: "some animations sink into the dais"). The
-- figure used to hang from its root at a fixed height, the block body's; the slim bodies have longer legs, and a gesture
-- that lowers the body was made for the block body too. Now the height comes from what touches the ground:
--   * at rest the lowest sole (a boot's too) stands on the dais;
--   * in a gesture nothing that carries the body goes under it: a sinking pose is lifted, a jump keeps its height, and a
--     seat, a knee or a deep crouch (the root lowered by the motion) is let down to it when it would hang over it.
-- Pure: Anim/PreviewRig measures the parts and moves the figure by what these say.

local PreviewStand = {}

export type Kind = "foot" | "leg" | "arm"

-- What of the body touches the ground, R15 and R6. The arms may dip a little: a hand leaned on the ground bends.
local PARTS: { [string]: Kind } = {
	LeftFoot = "foot",
	RightFoot = "foot",
	["Left Leg"] = "foot",
	["Right Leg"] = "foot",
	LeftLowerLeg = "leg",
	RightLowerLeg = "leg",
	LeftUpperLeg = "leg",
	RightUpperLeg = "leg",
	LowerTorso = "leg",
	UpperTorso = "leg",
	Torso = "leg",
	LeftHand = "arm",
	RightHand = "arm",
	LeftLowerArm = "arm",
	RightLowerArm = "arm",
}
PreviewStand.PARTS = PARTS

PreviewStand.DIP = 0.25 -- studs a hand may go under the ground before it lifts the body
PreviewStand.SOLE_MAX = 0.25 -- studs a boot's sole may reach under the foot; more is a spur or a cloth, not a sole
-- the motion's own lowering of the root (studs) from which the body is let down to the ground, and where it is all the way
PreviewStand.LOW = table.freeze({ 0.3, 0.9 })

-- Half the height of a part `size` big whose axes' upward shares are `up`: a foot is a box, the other limbs are round.
function PreviewStand.half(kind: Kind, up: { number }, size: { number }): number
	local x, y, z = math.abs(up[1]) * size[1], math.abs(up[2]) * size[2], math.abs(up[3]) * size[3]
	if kind == "foot" then
		return (x + y + z) / 2
	end
	return math.sqrt(x * x + y * y + z * z) / 2
end

-- How far the figure moves up (negative: down) so that it rests on `ground`: `low` = the lowest point of the feet, legs
-- and body, `arms` = of the hands and forearms, `lowered` = how far the motion lowers the root (0 at rest or in a jump).
function PreviewStand.shift(ground: number, low: number, arms: number, lowered: number): number
	local lift = math.max(ground - low, ground - PreviewStand.DIP - arms)
	if lift >= 0 then
		return lift
	end
	local from, to = PreviewStand.LOW[1], PreviewStand.LOW[2]
	return lift * math.clamp((lowered - from) / (to - from), 0, 1)
end

return PreviewStand

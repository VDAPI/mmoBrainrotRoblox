--!strict
-- The skeleton map of the basilisk (Data/QuadRigs; bones: art/zespol/potwory/basilisk/szkielet.py, 2026-12-23).
-- * The spine's shares: the hips turn against the chest (a lizard's wave runs through both ends of the trunk).
-- * The legs stand out to the sides: the elbow bends back, and the hind leg, folded flat at rest, opens a long way for
--   its step (the knee's large share). `tip`: the ball of the foot, so the heel peels off it without the toes sinking.

local function fore(side: string, tip: { number }): { any }
	return {
		{ bone = side .. "_Shoulder", swing = 1, fold = -0.7, spread = 1 },
		{ bone = side .. "_Elbow", fold = 1.3 },
		{ bone = side .. "_Paw", paw = 1, level = true, tip = tip },
	}
end
local function hind(side: string, tip: { number }): { any }
	return {
		{ bone = side .. "_Hip", swing = 1, fold = 1.4, spread = 1 },
		{ bone = side .. "_Knee", fold = -2.8 },
		{ bone = side .. "_Hock", paw = 1, level = true, tip = tip },
	}
end

return {
	marker = { "HR_Hock", "FR_Elbow" },
	rig = {
		body = "Root",
		steady = true,
		spine = {
			{ bone = "Pelvis", share = -0.5 },
			{ bone = "Spine", share = 0.6 },
			{ bone = "Chest", share = 0.9 },
		},
		neck = { { bone = "Neck1", share = 0.5 }, { bone = "Neck2", share = 0.5 } },
		head = "Head",
		jaw = { bone = "Jaw", sign = -1 },
		tail = { "Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6" },
		legs = {
			FL = fore("FL", { -0.08, -0.2, -0.34 }),
			FR = fore("FR", { 0.08, -0.2, -0.32 }),
			HL = hind("HL", { -0.14, -0.2, -0.32 }),
			HR = hind("HR", { 0.1, -0.2, -0.32 }),
		},
		muzzle = { bone = "Jaw", at = { -0.15, -0.2, -1.25 } },
	},
}

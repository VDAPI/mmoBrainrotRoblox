--!strict
-- The skeleton map of the lynx and the snow leopard (Data/QuadRigs; bones: art/zespol/potwory/lynx/szkielet.py,
-- 2026-12-23).
-- * The spine's shares sum to 0.5: the pelvis turns against the three joints ahead of it, so the back arches and
--   hollows from its middle (both ends drop or rise together) and a side bend swings the hips against the shoulders.
-- * A fore leg starts at its shoulder blade, which turns about its own middle: its top works under the skin of the back.
-- * A fore leg folds with the elbow going back and the forearm up in front; the paws curl their toes down.
-- * `tip`: the feet stand on the balls of the paws, so a paw peels off the ground heel first.
-- * `footShift`: the left hind foot stands half a paw behind the right in the model.

type Joint = { [string]: any }

local function fore(side: string): { Joint }
	return {
		{ bone = side .. "_Blade", swing = 0.4, spread = 1 },
		{ bone = side .. "_Shoulder", swing = 0.6, fold = -0.5 },
		{ bone = side .. "_Elbow", fold = 1 },
		{ bone = side .. "_Paw", paw = -1, level = true, tip = { 0, -0.14, -0.17 } },
	}
end
local function hind(side: string): { Joint }
	return {
		{ bone = side .. "_Hip", swing = 1, fold = 0.35, spread = 1 },
		{ bone = side .. "_Knee", fold = -1 },
		{ bone = side .. "_Hock", fold = 0.9 },
		{ bone = side .. "_Paw", paw = -1, level = true, tip = { 0, -0.11, -0.15 } },
	}
end

return {
	marker = { "HR_Hock", "FR_Elbow" },
	rig = {
		body = "Root",
		steady = true,
		footShift = { HL = { 0.04, 0, -0.1 }, HR = { -0.04, 0, 0.08 }, FL = { 0.03, 0, 0.07 }, FR = { 0.02, 0, 0.11 } },
		spine = {
			{ bone = "Pelvis", share = -0.6 },
			{ bone = "Spine1", share = 0.4 },
			{ bone = "Spine2", share = 0.4 },
			{ bone = "Chest", share = 0.3 },
		},
		neck = { { bone = "Neck1", share = 0.55 }, { bone = "Neck2", share = 0.45 } },
		head = "Head",
		jaw = { bone = "Jaw", sign = 1 },
		ears = { L = "EarL", R = "EarR" },
		tail = { "Tail1", "Tail2" },
		legs = { FL = fore("FL"), FR = fore("FR"), HL = hind("HL"), HR = hind("HR") },
	},
}

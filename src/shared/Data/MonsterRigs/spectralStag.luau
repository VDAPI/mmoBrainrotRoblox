--!strict
-- The skeleton map of the spectral stag (Data/QuadRigs; the model and its 29 bones: art/zespol/potwory/spectralStag,
-- 2026-12-25). Long legs on hooves: the elbow folds the forearm forward and the knee the cannon back under it, the
-- stifle goes forward and up and the hock after it; the hooves stay flat in the stance (`level`) and curl back in the
-- air. `trunk`: the ruff under the throat, which swings after the neck.

type Joint = { [string]: any }

local TIP = { 0, -0.101, -0.05 }
local function fore(side: string): { Joint }
	return {
		{ bone = side .. "_Shoulder", swing = 1, fold = -0.3, spread = 1 },
		{ bone = side .. "_Elbow", fold = 1 },
		{ bone = side .. "_Knee", fold = -1.5 },
		{ bone = side .. "_Hoof", paw = -1, level = true, tip = TIP },
	}
end
local function hind(side: string): { Joint }
	return {
		{ bone = side .. "_Hip", swing = 1, fold = 0.35, spread = 1 },
		{ bone = side .. "_Stifle", fold = -1 },
		{ bone = side .. "_Hock", fold = 0.95 },
		{ bone = side .. "_Hoof", paw = -1, level = true, tip = TIP },
	}
end

return {
	marker = { "Mane2", "HR_Stifle" },
	rig = {
		body = "Root",
		maxTurn = math.rad(14),
		spine = {
			{ bone = "Pelvis", share = -0.5 },
			{ bone = "Spine", share = 0.45 },
			{ bone = "Chest", share = 0.45 },
		},
		neck = { { bone = "Neck1", share = 0.55 }, { bone = "Neck2", share = 0.45 } },
		head = "Head",
		jaw = { bone = "Jaw", sign = 1 },
		ears = { L = "EarL", R = "EarR" },
		tail = { "Tail" },
		trunk = { "Mane1", "Mane2" },
		legs = { FL = fore("FL"), FR = fore("FR"), HL = hind("HL"), HR = hind("HR") },
	},
}

--!strict
-- The skeleton map of the swampToad (Data/QuadRigs; bones: art/zespol/potwory/swampToad/szkielet.py, 2026-12-23).
-- A frog's legs: the hind foot is a long third segment (Hock: heel to toes), folded flat under the shin at rest, so
-- the fold shares are large: the solver's least fold (-0.4) opens the leg nearly straight for the push of a hop. The
-- foot and the toes are kept flat (`level`) until the push lets them go and the heel peels off first. The elbows fold back
-- and out. No neck. `ears.L` is the throat sac hinged at the chin: earL + swells it.

local function fore(side: string): { any }
	return {
		{ bone = side .. "_Shoulder", swing = 1, fold = -0.55, spread = 1 },
		{ bone = side .. "_Elbow", fold = 1.25 },
		-- (the hand undoes the arm's own swing and fold: it stays nearly flat all the way, also as it lets go)
		{ bone = side .. "_Paw", swing = -0.85, fold = -0.7, paw = 1 },
	}
end

local function hind(side: string): { any }
	return {
		{ bone = side .. "_Hip", swing = 1, fold = 1.8, spread = 1 },
		{ bone = side .. "_Knee", fold = -4 },
		{ bone = side .. "_Hock", level = true },
		{ bone = side .. "_Paw", swing = -0.25, paw = 1, level = true },
	}
end

return {
	marker = { "HR_Hock", "FR_Elbow" },
	rig = {
		body = "Root",
		spine = {
			{ bone = "Pelvis", share = 0.3 },
			{ bone = "Spine", share = 0.35 },
			{ bone = "Chest", share = 0.35 },
		},
		neck = {},
		head = "Head",
		jaw = { bone = "Jaw", sign = -1 },
		ears = { L = "Throat" },
		-- (not a trunk: the groove of the lips, drawn back into the head by `kpitch` < 0 as the jaw opens)
		trunk = { "Maw" },
		tail = {},
		legs = { FL = fore("FL"), FR = fore("FR"), HL = hind("HL"), HR = hind("HR") },
		steady = true,
		footShift = { HL = { 0, -0.08, 0 }, HR = { 0, -0.08, 0 } }, -- the model stands on its hands: the hind soles hang over the ground
		muzzle = { bone = "Head", at = { 0, 0.11, -1.36 } },
	},
}

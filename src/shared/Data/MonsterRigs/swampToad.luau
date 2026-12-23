--!strict
-- The skeleton map of the swampToad (Data/QuadRigs; bones: art/zespol/potwory/swampToad/szkielet.py, 2026-12-23).

return {
	marker = { "HR_Hock", "FR_Elbow" },
	rig = {
		body = "Root",
		spine = {
			{ bone = "Pelvis", share = 0.3 },
			{ bone = "Spine", share = 0.35 },
			{ bone = "Chest", share = 0.35 },
		},
		neck = { { bone = "Neck", share = 1 } },
		head = "Head",
		tail = { "Tail1" },
		legs = {
		FL = {
			{ bone = "FL_Shoulder", swing = 1, fold = 0.35, spread = 1 },
			{ bone = "FL_Elbow", fold = -1 },
			{ bone = "FL_Paw", paw = 1 },
		},
		FR = {
			{ bone = "FR_Shoulder", swing = 1, fold = 0.35, spread = 1 },
			{ bone = "FR_Elbow", fold = -1 },
			{ bone = "FR_Paw", paw = 1 },
		},
		HL = {
			{ bone = "HL_Hip", swing = 1, fold = 0.3, spread = 1 },
			{ bone = "HL_Knee", fold = -1 },
			{ bone = "HL_Hock", fold = 0.9 },
			{ bone = "HL_Paw", paw = 1 },
		},
		HR = {
			{ bone = "HR_Hip", swing = 1, fold = 0.3, spread = 1 },
			{ bone = "HR_Knee", fold = -1 },
			{ bone = "HR_Hock", fold = 0.9 },
			{ bone = "HR_Paw", paw = 1 },
		},
		},
	},
}

--!strict
-- The skeleton map of the rabbit (Data/QuadRigs; bones: art/zespol/potwory/rabbit/szkielet.py, 2026-12-23). Three uses
-- of the roles are a hare's own:
-- * the back is hinged in the middle (Root carries it), so the loin takes the spine's flex the other way (share < 0):
--   arched, both ends drop; bent to a side, both ends come round;
-- * `tail` is the rump and the middle joints of the ears: the gaits' `tailWave` lifts the rump once a bound (the walk
--   has no pitch of its own) and the ears follow it down their lag; `tail` < 0 lays the ears back at speed;
-- * `trunk` (the pendulum behind the head) is the scut and the ears' tips: they trail the head's moves and overshoot.
-- `H?_Croup` never turns: the engine centres a stride under a leg's first joint, and a hare's hind feet come down far
-- ahead of its hips. The hind legs rest folded (the model sits): fold < 0 opens them, so their shares are large.

return {
	marker = { "HR_Hock", "FR_Elbow" },
	rig = {
		body = "Root",
		spine = {
			{ bone = "Loin", share = -0.55 },
			{ bone = "Chest", share = 0.45 },
		},
		neck = { { bone = "Neck", share = 1 } },
		head = "Head",
		ears = { L = "EarL1", R = "EarR1" },
		tail = { "Rump", "EarL2", "EarR2" },
		trunk = { "Tail1", "EarL3", "EarR3" },
		legs = {
			FL = {
				{ bone = "FL_Shoulder", swing = 1, fold = -0.6, spread = 1 },
				{ bone = "FL_Elbow", fold = 1.3 },
				{ bone = "FL_Paw", paw = -1, level = true, tip = { 0, -0.17, -0.32 } },
			},
			FR = {
				{ bone = "FR_Shoulder", swing = 1, fold = -0.6, spread = 1 },
				{ bone = "FR_Elbow", fold = 1.3 },
				{ bone = "FR_Paw", paw = -1, level = true, tip = { 0, -0.17, -0.32 } },
			},
			HL = {
				{ bone = "HL_Croup" },
				{ bone = "HL_Hip", swing = 1, fold = 1.6, spread = 1 },
				{ bone = "HL_Knee", fold = -3.2 },
				{ bone = "HL_Hock", fold = 2.8, paw = -1, level = true },
				{ bone = "HL_Paw", tip = { 0, -0.1, -0.2 } },
			},
			HR = {
				{ bone = "HR_Croup" },
				{ bone = "HR_Hip", swing = 1, fold = 1.6, spread = 1 },
				{ bone = "HR_Knee", fold = -3.2 },
				{ bone = "HR_Hock", fold = 2.8, paw = -1, level = true },
				{ bone = "HR_Paw", tip = { 0, -0.1, -0.2 } },
			},
		},
	},
}

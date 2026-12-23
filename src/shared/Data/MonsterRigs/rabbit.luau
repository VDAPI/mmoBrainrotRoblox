--!strict
-- The skeleton map of the rabbit (Data/QuadRigs; bones: art/zespol/potwory/rabbit/szkielet.py, 2026-12-23). Three uses
-- of the roles are a hare's own:
-- * the back is hinged in the middle (Root carries it), so the loin takes the spine's flex the other way (share < 0):
--   arched, both ends drop; bent to a side, both ends come round;
-- * `tail` is the rump and the ears' roots (`ears` their middle joints): the gaits' `tailWave` lifts the rump once a
--   bound (the walk has no pitch of its own) and the ears follow it down their lag; `tail` < 0 lays the ears back at
--   speed;
-- * `trunk` (the pendulum behind the head) is the scut and the ears' tips: they trail the head's moves and overshoot.
-- `H?_Croup` never turns: the engine centres a stride under a leg's first joint, and a hare's hind feet come down far
-- ahead of its hips. The hind legs rest folded (the model sits): fold < 0 opens them, so their shares are large.

type Joint = { [string]: any }

local function fore(side: string): { Joint }
	return {
		{ bone = side .. "_Shoulder", swing = 1, fold = -0.6, spread = 1 },
		{ bone = side .. "_Elbow", fold = 1.3 },
		{ bone = side .. "_Paw", paw = -1, level = true, tip = { 0, -0.17, -0.32 } },
	}
end
local function hind(side: string): { Joint }
	return {
		{ bone = side .. "_Croup" },
		{ bone = side .. "_Hip", swing = 1, fold = 1.6, spread = 1 },
		{ bone = side .. "_Knee", fold = -3.2 },
		{ bone = side .. "_Hock", fold = 2.8, paw = -1, level = true },
		{ bone = side .. "_Paw", tip = { 0, -0.1, -0.2 } },
	}
end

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
		ears = { L = "EarL2", R = "EarR2" },
		tail = { "Rump", "EarL1", "EarR1" },
		trunk = { "Tail1", "EarL3", "EarR3" },
		legs = { FL = fore("FL"), FR = fore("FR"), HL = hind("HL"), HR = hind("HR") },
	},
}

--!strict
-- The skeleton map of the rotEnt (Data/RigidRigs; bones: art/zespol/potwory/rotEnt/szkielet.py, 2026-12-23) for
-- Logic/RigidLimbs: places in studs of the model itself (front -Z, its right +X); `on` = the trunk bone a limb grows from.

return {
	limbs = {
		trunk = {
			names = { "Trunk_1", "Trunk_2", "Trunk_3" },
			top = { -0.2, 6.6, 1.05 },
			radius = { 0.95, 0.8, 0.6 },
			foot = { -0.35, 0.75, 0.5, 1.1 }, -- the stump: middle, radius
		},
		span = 2.958, -- from the joint of Trunk_1 to that of Trunk_3
		-- the right one, the left one
		arms = {
			{ names = { "ArmR_1", "ArmR_2", "ArmR_3" }, on = 2, tip = { 1.75, 5.35, 0.35 } },
			{ names = { "ArmL_1", "ArmL_2", "ArmL_3" }, on = 2, tip = { -3, 4.95, 0.3 } },
		},
		branches = {
			{ name = "Branch_F", on = 2, tip = { 0.3, 5, -0.7 }, arm = 1 },
			{ name = "Branch_FL", on = 3, tip = { -1.6, 5.95, -0.55 }, arm = 0 },
			{ name = "Branch_BL", on = 3, tip = { -1.95, 6.2, 2 }, arm = 0 },
			{ name = "Branch_C", on = 2, tip = { -1.65, 3.8, -0.95 }, arm = 2 },
		},
		-- clockwise from the front (seen from above)
		roots = {
			{ names = { "RootF1_1", "RootF1_2" }, tip = { 0.55, 0.14, -3.2 } },
			{ names = { "RootF2_1", "RootF2_2" }, tip = { 1.8, 0.14, -2.75 } },
			{ names = { "RootR_1", "RootR_2" }, tip = { 2.75, 0.16, 0.15 } },
			{ names = { "RootRB_1", "RootRB_2" }, tip = { 2.35, 0.16, 1.95 } },
			{ names = { "RootB_1", "RootB_2" }, tip = { -0.95, 0.14, 3.2 } },
			{ names = { "RootLB_1", "RootLB_2" }, tip = { -2.8, 0.15, 1.5 } },
			{ names = { "RootL_1", "RootL_2" }, tip = { -2.95, 0.15, -0.65 } },
			{ names = { "RootFL_1", "RootFL_2" }, tip = { -2.15, 0.13, -2.2 } },
		},
	},
}

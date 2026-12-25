--!strict
-- The skeleton map of the ice wraith (Data/BipedRigs; bones: art/zespol/potwory/iceWraith/build.py, 2026-12-25).
-- The bones carry the pose's own names. It has no legs: the feet are points in the air under the robe, and the robe
-- hangs on five chains of bones (RobeFR, RobeFL ahead, RobeSR, RobeSL at the sides, RobeB behind) that
-- Logic/SpiritMotion swings by their own names (Data/MonsterStyles/IceWraith `trail.chains`). The front ones stand in
-- for the thigh and the shin, which the pose cannot do without.
-- LeftToeBase / RightToeBase, which this body has no bones for, drive the claws: tL / tR close them to the palm (-)
-- or stretch them open (+).

return {
	bones = {
		LeftUpLeg = "RobeFL1",
		LeftLeg = "RobeFL2",
		RightUpLeg = "RobeFR1",
		RightLeg = "RobeFR2",
		LeftToeBase = "ClawsL",
		RightToeBase = "ClawsR",
	},
	virtual = {
		LeftFoot = { from = "LeftLeg", offset = { 0, -1.4, 0 } },
		RightFoot = { from = "RightLeg", offset = { 0, -1.4, 0 } },
	},
	unit = { bone = "Hips", height = 3.1 },
	-- between the claws of the right hand
	muzzle = { key = "RightHand", offset = { 0, -0.75, -0.35 } },
}

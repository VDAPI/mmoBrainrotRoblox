--!strict
-- The skeleton map of the gargoyle (Data/BipedRigs; bones: art/zespol/potwory/gargoyle/build.py, 2026-12-25).
-- The bones carry the pose's own names. The pose has no keys for a third pair of limbs, so the clavicles and the toes,
-- which this body has no bones for, drive the wings, each as a turn from the bone it hangs on (the arms hang on the
-- chest and do not follow them):
-- * LeftShoulder / RightShoulder -> WingL / WingR, the wing at the shoulder blade: cLf / cRf swing it out from behind
--   the back (+), cLu / cRu raise it upright (+) or tip its top outward (-);
-- * LeftToeBase / RightToeBase -> WingTipL / WingTipR, the fan of its fingers at the wing's wrist: tL / tR open it (-)
--   or fold it to the arm (+).
-- The gait's toe roll (Logic/BipedMotion) so stirs the fans a little with every step.

return {
	bones = {
		LeftShoulder = "WingL",
		RightShoulder = "WingR",
		LeftToeBase = "WingTipL",
		RightToeBase = "WingTipR",
	},
	unit = { bone = "Hips", height = 2.05 },
	legPlane = true, -- the legs stand splayed
	-- the open maw, ahead of the head bone
	muzzle = { key = "Head", offset = { 0, 0, -0.75 } },
}

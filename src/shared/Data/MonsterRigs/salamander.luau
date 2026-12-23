--!strict
-- The skeleton map of the salamander (Data/BipedRigs; bones: art/zespol/potwory/salamander/szkielet.py, 2026-12-23).
-- The bones carry the pose's own names. The pose has no keys for a tail or ears (the wyvern's tail just rides its
-- pelvis), so the keys this body has no use for drive them, each as a turn from the bone it hangs on:
-- * LeftShoulder -> Tail1, the tail's root: cLf swings the whole tail (+ = to the left), cLu rolls it;
-- * LeftToeBase -> Tail2: tL lifts (-) and lowers (+) the tail;
-- * RightShoulder -> Flame, the tail's end: cRf swings it (+ = to the right), cRu tips the flame to the left (+);
-- * RightToeBase -> Ears, both on one bone: tR lays them back (+) and pricks them (-).
-- The gait's toe roll (Logic/BipedMotion) so waves the tail and flicks the ears once a stride, half a stride apart.

return {
	bones = {
		LeftShoulder = "Tail1",
		LeftToeBase = "Tail2",
		RightShoulder = "Flame",
		RightToeBase = "Ears",
	},
	unit = { bone = "Hips", height = 0.5 },
	legPlane = true, -- the legs stand splayed
	-- the mouth, ahead of the head bone
	muzzle = { key = "Head", offset = { -0.02, 0.05, -0.46 } },
}

--!strict
-- The skeleton map of the bogSerpent (Data/RigidRigs; bones: art/zespol/potwory/bogSerpent/szkielet.py, 2026-12-23).
-- * `neck` is listed from the head down, so the engine's growing share (Logic/RigidMotion bonesLayer) bends the base
--   most: the whole neck throws itself forward and the head stays the aimed end. The jaw is in the list too:
--   whatever throws the neck forward (a strike, a spit, the fall of a death) opens the mouth with it.
-- * `coil`: the stretches of the closed ring, each on a joint far along its tangent (a turn shifts it in or out);
--   ten of them at a lag of 0.2 make two whole waves, so the ring's ends always meet.
-- * `tail`: from the neck's root back along the inner coil to the tip.
-- * `muzzle`: the bone its shots leave (client/Anim/RigidRig), the mouth in shares of the height (front -Z).

return {
	tail = { "Tail_1", "Tail_2", "Tail_3", "Tail_4", "Tail_5", "Tail_6" },
	coil = {
		"Coil_1",
		"Coil_2",
		"Coil_3",
		"Coil_4",
		"Coil_5",
		"Coil_6",
		"Coil_7",
		"Coil_8",
		"Coil_9",
		"Coil_10",
	},
	neck = { "Neck_5", "Neck_4", "Neck_3", "Jaw", "Neck_2", "Neck_1" },
	head = { "Head" },
	muzzle = { bone = "Head", at = { -0.06, 0.88, -0.41 } },
}

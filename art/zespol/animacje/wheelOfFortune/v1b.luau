--!strict
-- Wheel of Fortune v1b (animacje.wheelOfFortune, R01): the capstan. The wheel lies flat and he shoves its bar round from the side.
-- 0.14: turned to the right, both hands on the bar (right above left), the left foot dug in behind. 0.21-0.33: strain, the body sinks lower and
-- lower against it, the elbows bent. 0.38: it gives, the front foot leaves the ground. 0.50 (hit): shoved away: the foot lands far ahead, one
-- slope from the heel to the hands, and he already turns with it. 0.57-0.66: both hands ride the rim on, one wide level arc across the front to
-- the far left, the trunk wound after them; 0.75 stands. The bar hand is low, so the mace lies level along the rim and a staff stands clear of the head.
-- One set of keys for every weapon (mace = FORWARD, holy staff = UPRIGHT mount).
-- Arms by kolo.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions.

return {
	keys = {
		-- turns to the bar, the left foot goes back
		{
			t = 0.06,
			pose = {
				root = { -2, -24, 0, -0.06 },
				waist = { -3, -10, 0 },
				rShoulder = { 40.9, 1.5, -9.9 },
				rElbow = { 25.7, 0, 0 },
				rWrist = { -41, 0, 6.8 },
				lShoulder = { -18.7, 3.5, 3.5 },
				lElbow = { 88.9, 0, 0 },
				lWrist = { 0.8, 0, -0.1 },
				rHip = { 39.4, -0.9, 0.2 },
				lHip = { 35.9, -3.2, -12.7 },
				rKnee = { 59.7 },
				lKnee = { 82.9 },
				neck = { 5, 4, 0 },
			},
		},
		-- HANDS ON: the bar taken before the chest, the drive foot dug in
		{
			t = 0.14,
			pose = {
				root = { -14, -74, 0, -0.3 },
				waist = { -6, -14, 0 },
				rShoulder = { 42, 0.9, -0.5 },
				rElbow = { 68, 0, 0 },
				rWrist = { -59.9, 0, -37.7 },
				lShoulder = { 32.3, -20.6, 8.7 },
				lElbow = { 52.2, 0, 0 },
				lWrist = { -2.6, 0, 0.1 },
				rHip = { 70.7, -8.6, -2.8 },
				lHip = { 29.7, -4.2, -11.2 },
				rKnee = { 81.8 },
				lKnee = { 88.8 },
				neck = { 11.8, 13.2, 0 },
			},
		},
		-- the shoulders go in
		{
			t = 0.21,
			pose = {
				root = { -26, -80, 0, -0.42 },
				waist = { -12, -20, 0 },
				rShoulder = { 59.6, 11.8, 2.4 },
				rElbow = { 69.4, 0, 0 },
				rWrist = { -60, 0, -44 },
				lShoulder = { 30.3, -31.6, -0.3 },
				lElbow = { 80.2, 0, 0 },
				lWrist = { 0.4, 0, 0.1 },
				rHip = { 90.8, -38.5, -38.3 },
				lHip = { 41.5, 2.5, -10.3 },
				rKnee = { 90.8 },
				lKnee = { 95.1 },
				neck = { 19.5, 16, 0 },
			},
		},
		-- STRAIN: lower and lower, the wheel creeps
		{
			t = 0.31,
			pose = {
				root = { -37, -80, 0, -0.55 },
				waist = { -15, -24, 0 },
				rShoulder = { 70.6, 13.8, 5.4 },
				rElbow = { 74.4, 0, 0 },
				rWrist = { -60, 0, -56 },
				lShoulder = { 41.3, -45.9, -14.8 },
				lElbow = { 87.2, 0, 0 },
				lWrist = { 1.3, 0, 0.5 },
				rHip = { 109.5, -1.5, -1.2 },
				lHip = { 53.5, 2.1, -11.5 },
				rKnee = { 100.6 },
				lKnee = { 102.3 },
				neck = { 25, 21.1, 0 },
			},
		},
		-- it gives, the front foot leaves the ground
		{
			t = 0.38,
			pose = {
				root = { -38, -80, 0, -0.4 },
				waist = { -13, -25, 0 },
				rShoulder = { 105.6, 15.6, 2.4 },
				rElbow = { 34.3, 0, 0 },
				rWrist = { -59.8, 0, -45.9 },
				lShoulder = { 73.6, -43.3, -18.2 },
				lElbow = { 49.9, 0, 0 },
				lWrist = { 0.4, 0, -0.2 },
				rHip = { 109.1, -6.3, -7.3 },
				lHip = { 53.5, 3.2, -9.1 },
				rKnee = { 94.4 },
				lKnee = { 93.9 },
				neck = { 34.6, 28.2, 0 },
			},
		},
		-- the legs drive through
		{
			t = 0.44,
			pose = {
				root = { -39, -78, 0, -0.25 },
				waist = { -10, -26, 0 },
				rShoulder = { 122, 15.2, 0.8 },
				rElbow = { 13.5, 0, 0 },
				rWrist = { -59.9, 0, -35.2 },
				lShoulder = { 84.3, -36.9, -18.8 },
				lElbow = { 40.2, 0, 0 },
				lWrist = { -1.7, 0, -0.5 },
				rHip = { 97.9, -2.2, 0.3 },
				lHip = { 53.1, 1, -8.9 },
				rKnee = { 49.1 },
				lKnee = { 84.4 },
				neck = { 39.6, 31.9, 0 },
			},
		},
		-- HIT: the wheel shoved away, one line from the heel to the hands
		{
			t = 0.5,
			pose = {
				root = { -34, -66, 0, -0.22 },
				waist = { -10, -18, 0 },
				rShoulder = { 130.3, 49.3, 20.7 },
				rElbow = { 3.2, 0, 0 },
				rWrist = { -58.1, 0, -5.9 },
				lShoulder = { 49.3, -13.6, -12.3 },
				lElbow = { 86.2, 0, 0 },
				lWrist = { 1.4, 0, 0.1 },
				rHip = { 75.9, -24.2, -15 },
				lHip = { 50.2, -17.8, -19.9 },
				rKnee = { 27.2 },
				lKnee = { 84.9 },
				neck = { 40, 41.8, 0 },
			},
		},
		-- after it: the arms sweep round with the bar
		{
			t = 0.57,
			pose = {
				root = { -18, -36, 0, -0.4 },
				waist = { -10, 14, 0 },
				rShoulder = { 136, 64.2, 42.8 },
				rElbow = { 1.5, 0, 0 },
				rWrist = { -58.9, 0, 30.8 },
				lShoulder = { 49.7, -9.3, -18.4 },
				lElbow = { 77.4, 0, 0 },
				lWrist = { 1.3, 0, 0.4 },
				rHip = { 67.8, -56.7, -18.3 },
				lHip = { 39.3, -55.5, -31.7 },
				rKnee = { 53.8 },
				lKnee = { 102.1 },
				neck = { 28.7, 20.5, 0 },
			},
		},
		-- it runs by itself, the body comes up and round
		{
			t = 0.66,
			pose = {
				root = { -6, -2, 0, -0.32 },
				waist = { -6, 28, 0 },
				rShoulder = { 99, 23.2, 20.8 },
				rElbow = { 0.5, 0, 0 },
				rWrist = { -59.9, 0, -1.2 },
				lShoulder = { 52.3, -8.6, -23.3 },
				lElbow = { 50.2, 0, 0 },
				lWrist = { -0.6, 0, 0.1 },
				rHip = { 58.2, -16.4, 32 },
				lHip = { 48.6, -34.1, -36 },
				rKnee = { 90.3 },
				lKnee = { 99.4 },
				neck = { 17.4, -26.7, 0 },
			},
		},
		-- the right foot comes home
		{
			t = 0.71,
			pose = {
				root = { -2, 2, 0, -0.14 },
				waist = { -2, 16, 0 },
				rShoulder = { 50.3, -29.4, -35.8 },
				rElbow = { 28.6, 0, 0 },
				rWrist = { -57.4, 0, 19.5 },
				lShoulder = { 27.8, -8.6, -24.3 },
				lElbow = { 46.4, 0, 0 },
				lWrist = { 1, 0, 0 },
				rHip = { 41.4, -14.8, 17.2 },
				lHip = { 46.7, 3.6, -0.5 },
				rKnee = { 77.7 },
				lKnee = { 74.8 },
				neck = { 9.9, -18.1, 0 },
			},
		},
		-- stands
		{
			t = 0.75,
			pose = {
				root = { 0, 0, 0, -0.01 },
				waist = { 0, 0, 0 },
				rShoulder = { 39.4, -8.8, -7.8 },
				rElbow = { 9.8, 0, 0 },
				rWrist = { -35.3, 0, 6.5 },
				lShoulder = { -8, -0.3, -11.9 },
				lElbow = { 45.5, 0, 0 },
				lWrist = { 0.6, 0, 0 },
				rHip = { 32.7, -5.7, 0.6 },
				lHip = { 32.7, 5.7, -0.6 },
				rKnee = { 56.4 },
				lKnee = { 56.4 },
				neck = { 6, 0, 0 },
			},
		},
	},
	recover = 0.3,
	hit = 0.5,
	lock = true,
	smooth = true,
}

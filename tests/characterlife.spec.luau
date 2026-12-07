--!strict
-- The living layer of player characters (owner 2026-12-07): lean, landing dip, combat stance, head.
local CharacterLife = require("../src/shared/Logic/CharacterLife")
local Data = require("../src/shared/Data/CharacterLife")
local T = require("./Test")

local function input(o: { [string]: any }): CharacterLife.Input
	return {
		now = o.now or 0,
		dt = o.dt or 1 / 60,
		forward = o.forward or 0,
		speed = o.speed or math.abs(o.forward or 0),
		yaw = o.yaw or 0,
		vertical = o.vertical or 0,
		grounded = if o.grounded == nil then true else o.grounded,
		free = if o.free == nil then true else o.free,
		fightAgo = o.fightAgo,
		busy = o.busy or false,
		look = o.look,
	}
end

local function run(state: CharacterLife.State, frames: number, o: { [string]: any }, family: string?)
	local pose, arms, w
	local t = o.now or 0
	for _ = 1, frames do
		local i = table.clone(o)
		i.now = t
		pose, arms, w = CharacterLife.step(state, input(i), family or "unarmed")
		t += 1 / 60
	end
	return pose, arms, w
end

T.describe("CharacterLife", function()
	T.it("leans forward at a run (negative pitch) and banks into a turn", function()
		local s = CharacterLife.new()
		local pose = run(s, 120, { forward = 16 })
		T.expect((pose :: any).root[1] < -Data.lean.run * 0.8).toBe(true)
		local turning = CharacterLife.new()
		local yaw = 0
		local last
		for i = 1, 90 do
			yaw += 1.5 / 60
			last = CharacterLife.step(turning, input({ now = i / 60, forward = 14, yaw = yaw }), "unarmed")
		end
		T.expect(math.abs((last :: any).root[3]) > 3).toBe(true)
	end)

	T.it("dips after a hard landing and stands up again", function()
		local s = CharacterLife.new()
		run(s, 30, { grounded = false, vertical = -70 })
		local pose = run(s, 8, { now = 1, grounded = true })
		T.expect((pose :: any).rKnee[1] > 10).toBe(true)
		T.expect((pose :: any).root[4] < -0.1).toBe(true)
		local after = run(s, 60, { now = 2, grounded = true })
		T.expect((after :: any).rKnee).toBe(nil)
	end)

	T.it("a short hop does not dip", function()
		local s = CharacterLife.new()
		run(s, 10, { grounded = false, vertical = -10 })
		local pose = run(s, 5, { now = 1, grounded = true })
		T.expect((pose :: any).rKnee).toBe(nil)
	end)

	T.it("the combat stance rises after a fight, keeps down while busy and fades later", function()
		local s = CharacterLife.new()
		local _, arms, w = run(s, 30, { fightAgo = 1 }, "blade")
		T.expect(w).toBe(1)
		T.expect((arms :: any).lShoulder ~= nil).toBe(true)
		local _, _, busyW = run(s, 60, { fightAgo = 1, busy = true }, "blade")
		T.expect(busyW).toBe(0)
		run(s, 30, { fightAgo = 1 }, "blade")
		local _, _, later = run(s, 60, { fightAgo = Data.stance.seconds + 1 }, "blade")
		T.expect(later).toBe(0)
	end)

	T.it("no layer while swimming, climbing or riding", function()
		local s = CharacterLife.new()
		local pose, arms, w = run(s, 10, { forward = 10, free = false, fightAgo = 0 })
		T.expect(pose).toBe(nil)
		T.expect(arms).toBe(nil)
		T.expect(w).toBe(0)
	end)

	T.it("the head follows the camera within its limits, not when looking behind", function()
		local s = CharacterLife.new()
		local pose = run(s, 120, { look = { 110, 0 } })
		T.expect(math.abs((pose :: any).neck[2] - Data.head.yaw) < 1).toBe(true)
		local back = CharacterLife.new()
		local p2 = run(back, 60, { look = { 170, 0 } })
		T.expect((p2 :: any).neck).toBe(nil)
	end)

	T.it("every weapon family has a stance and blending is linear", function()
		for _, family in Data.FAMILY do
			T.expect({ family, Data.STANCES[family] ~= nil }).toEqual({ family, true })
		end
		local mid = CharacterLife.blend(
			{ rShoulder = { 0, 0, 0 } },
			{ rShoulder = { 20, 10, 0 }, lElbow = { 40, 0, 0 } },
			0.5
		)
		T.expect(mid.rShoulder[1]).toBe(10)
		T.expect(mid.lElbow[1]).toBe(20)
		T.expect(CharacterLife.familyOf("longbow")).toBe("bow")
		T.expect(CharacterLife.familyOf(nil)).toBe("unarmed")
	end)
end)

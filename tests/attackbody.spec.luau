--!strict
local Test = require("./Test")
local describe, it, expect = Test.describe, Test.it, Test.expect

local AttackBody = require("../src/shared/Logic/AttackBody")
local AttackBodyData = require("../src/shared/Data/AttackBody")
local AttackMotions = require("../src/shared/Data/AttackMotions")
local AttackPose = require("../src/shared/Logic/AttackPose")

describe("Body layer of basic attacks (owner 2026-12-07)", function()
	it("every attack motion has a body layer with sane joints and sizes", function()
		local joints = { root = 5, lHip = 3, rHip = 3, lKnee = 3, rKnee = 3 }
		for name in AttackMotions.motions do
			local def = AttackBodyData.MOTIONS[name]
			expect({ name, def ~= nil }).toEqual({ name, true })
			for _, shape in { def.wind, def.hit } do
				for joint, a in shape do
					expect({ name, joint, joints[joint] ~= nil and #a <= joints[joint] }).toEqual({ name, joint, true })
					for i, v in a do
						local limit = if joint == "root" and i >= 4 then 1 else 40
						expect({ name, joint, i, math.abs(v) <= limit }).toEqual({ name, joint, i, true })
					end
				end
			end
		end
	end)

	it("winds up before the hit, lands the blow at the hit and lets go by the end", function()
		local timing = AttackPose.timing("slash1h", nil, 1)
		local w0, h0 = AttackBody.envelope(0, timing)
		expect({ w0, h0 }).toEqual({ 0, 0 })
		local w1, h1 = AttackBody.envelope(timing.windup, timing)
		expect(w1).toBeNear(1, 1e-6)
		expect(h1).toBe(0)
		local w2, h2 = AttackBody.envelope(timing.hitAt + 1e-4, timing)
		expect(w2 < 0.05 and h2 > 0.95).toBe(true)
		local w3, h3 = AttackBody.envelope(timing.total, timing)
		expect({ w3, h3 }).toEqual({ 0, 0 })
		local _, late = AttackBody.envelope(timing.total - 1e-3, timing)
		expect(late < 0.05).toBe(true)
	end)

	it("steps in at the hit, mirrors the reverse cut and fades while running", function()
		local timing = AttackPose.timing("slash1h", nil, 2)
		local at = timing.hitAt + 0.01
		local one = AttackBody.pose("slash1h", 1, at, AttackPose.timing("slash1h", nil, 1), 1) :: any
		local two = AttackBody.pose("slash1h", 2, at, timing, 1) :: any
		expect(one.root[5] > 0.3).toBe(true)
		expect(one.root[2] > 0 and two.root[2] < 0).toBe(true)
		expect(AttackBody.scale(0)).toBe(1)
		expect(AttackBody.scale(100)).toBeNear(AttackBodyData.moving, 1e-9)
		expect(AttackBody.pose("slash1h", 1, at, timing, 0)).toBe(nil)
		expect(AttackBody.pose("nope", 1, at, timing, 1)).toBe(nil)
	end)

	it("adds two poses joint by joint", function()
		local sum = AttackBody.add({ root = { 1, 2, 0, 0.1 } }, { root = { 1, 0, 0, 0, 0.5 }, lKnee = { 5 } }) :: any
		expect(sum.root).toEqual({ 2, 2, 0, 0.1, 0.5 })
		expect(sum.lKnee).toEqual({ 5 })
		expect(AttackBody.add(nil, nil)).toBe(nil)
	end)
end)

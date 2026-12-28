--!strict
-- Owner 2026-12-15 (audit R01 zbieranie): personal nodes (Logic/GatherSpot) and the gathering motions
-- (Logic/GatherPose).

local GatherNodes = require("../src/shared/Data/GatherNodes")
local GatherPose = require("../src/shared/Logic/GatherPose")
local GatherSpot = require("../src/shared/Logic/GatherSpot")
local SkillPose = require("../src/shared/Logic/SkillPose")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("GatherSpot (P1)", function()
	it("keys a node by map, kind and rounded place, as the minimap sketch rounds it", function()
		expect(GatherSpot.key("meadows", "vein_copper", 120.4, -33.6)).toBe("meadows:vein_copper:120:-34")
		-- the sketch stores round(x); keying the rounded value again gives the same spot
		expect(GatherSpot.key("meadows", "vein_copper", 120, -34)).toBe("meadows:vein_copper:120:-34")
		expect(GatherSpot.key("meadows", "vein_copper", 120.5, 0)).toBe("meadows:vein_copper:121:0")
	end)
	it("finds the spent look of procedural parts and mesh pieces", function()
		expect(GatherSpot.spentLook("Ore")).toBe("ore")
		expect(GatherSpot.spentLook("vein_2")).toBe("ore")
		expect(GatherSpot.spentLook("Glint")).toBe("ore")
		expect(GatherSpot.spentLook("Rock")).toBe("rock")
		expect(GatherSpot.spentLook("side_3.001")).toBe("rock")
		expect(GatherSpot.spentLook("Stem")).toBe("hide")
		expect(GatherSpot.spentLook("petal_1")).toBe("hide")
		expect(GatherSpot.spentLook("Leaf")).toBe("wilt")
		expect(GatherSpot.spentLook("Post")).toBe(nil)
	end)
	it("counts down and formats the timer", function()
		expect(GatherSpot.left(100, 57.2)).toBe(43)
		expect(GatherSpot.left(100, 120)).toBe(0)
		expect(GatherSpot.clock(42)).toBe("0:42")
		expect(GatherSpot.clock(65)).toBe("1:05")
		expect(GatherSpot.clock(0.2)).toBe("0:01")
		expect(GatherSpot.clock(-3)).toBe("0:00")
	end)
	it("prunes the spots whose time is over", function()
		local spent = { a = 10, b = 50, c = 30 }
		expect(GatherSpot.prune(spent, 30)).toEqual({ "a", "c" })
		expect(spent).toEqual({ b = 50 })
	end)
end)

describe("GatherSpot places (2026-12-28)", function()
	it("come back from their attribute as they went in, on whole studs", function()
		local text = GatherSpot.encode({ { map = "meadows", x = -12.4, z = 300 }, { map = "city", x = 5, z = -0.2 } })
		expect(GatherSpot.decode(text)).toEqual({
			{ map = "meadows", x = -12, z = 300 },
			{ map = "city", x = 5, z = 0 },
		})
		expect(GatherSpot.decode("")).toEqual({})
	end)
end)

describe("GatherPose (P3)", function()
	local ore = GatherNodes.get("vein_copper") :: GatherNodes.NodeKind
	local herb = GatherNodes.get("bush_meadowsweet") :: GatherNodes.NodeKind

	it("lands every blow inside the gather, in order, one per swing", function()
		local strikes = GatherPose.strikes(ore.time)
		expect(#strikes).toBe(GatherPose.SWINGS)
		local last = 0
		for _, t in strikes do
			expect(t > last).toBe(true)
			expect(t < ore.time).toBe(true)
			last = t
		end
		expect(GatherPose.pull(herb.time) < herb.time).toBe(true)
	end)
	it("builds motions with rising key times that end with the gather", function()
		for _, case in { { "ore", ore.time }, { "herb", herb.time } } do
			local motion = GatherPose.motion(case[1] :: string, case[2] :: number)
			assert(motion, "motion")
			local last = 0
			for _, key in motion.keys do
				expect(key.t > last).toBe(true)
				last = key.t
			end
			expect(last <= (case[2] :: number) + 0.06).toBe(true)
			expect(SkillPose.duration(motion) > (case[2] :: number) - 0.3).toBe(true)
		end
		expect(GatherPose.motion("fishing", 1)).toBe(nil)
	end)
	it("brings the pick down at each blow (the handle below the raise)", function()
		local motion = GatherPose.mine(ore.time)
		local function rise(t: number): number
			local pose = SkillPose.sample(motion, t)
			local function x(joint: string): number
				local a = pose[joint]
				return if a then a[1] or 0 else 0
			end
			return x("rShoulder") + x("rElbow") + x("rWrist")
		end
		for _, t in GatherPose.strikes(ore.time) do
			expect(rise(t) < 20).toBe(true)
			expect(rise(t - 0.25 * ore.time / GatherPose.SWINGS) > 120).toBe(true)
		end
	end)
end)

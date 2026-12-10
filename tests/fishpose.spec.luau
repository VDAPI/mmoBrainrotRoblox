--!strict
-- Owner 2026-12-10: the fishing rod's arm poses (Logic/FishPose) and the easier minigame (Data/Fish).

local Fish = require("../src/shared/Data/Fish")
local FishPose = require("../src/shared/Logic/FishPose")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local CAST, REEL = Fish.CAST_SECONDS, Fish.REEL_SECONDS

describe("FishPose (owner 2026-12-10)", function()
	it("holds the rod raised forward, low over the water while waiting", function()
		expect(FishPose.rodRise(FishPose.target("hold", 0, CAST, REEL))).toBeBetween(35, 65)
		expect(FishPose.rodRise(FishPose.target("wait", 0, CAST, REEL))).toBeBetween(20, 50)
	end)
	it("swings the rod back over the shoulder, then snaps it forward", function()
		local back = FishPose.rodRise(FishPose.target("cast", CAST * 0.42, CAST, REEL))
		local snap = FishPose.rodRise(FishPose.target("cast", CAST * 0.6, CAST, REEL))
		expect(back).toBeBetween(150, 230)
		expect(snap).toBeBetween(10, 50)
		-- the cast ends in the wait pose
		expect(FishPose.rodRise(FishPose.target("cast", CAST, CAST, REEL))).toBeNear(
			FishPose.rodRise(FishPose.target("wait", 0, CAST, REEL)),
			0.01
		)
	end)
	it("pulls up on a bite and yanks at the reel, back to the hold at its end", function()
		local wait = FishPose.rodRise(FishPose.target("wait", 0, CAST, REEL))
		expect(FishPose.rodRise(FishPose.target("bite", 0, CAST, REEL)) > wait + 30).toBe(true)
		expect(FishPose.rodRise(FishPose.target("reel", REEL * 0.3, CAST, REEL)) > 120).toBe(true)
		expect(FishPose.rodRise(FishPose.target("reel", REEL, CAST, REEL))).toBeNear(
			FishPose.rodRise(FishPose.target("hold", 0, CAST, REEL)),
			2
		)
	end)
	it("blends a new phase in from the last pose", function()
		local from = FishPose.target("wait", 0, CAST, REEL)
		local start = FishPose.sample("bite", 0, from, CAST, REEL)
		expect(FishPose.rodRise(start)).toBeNear(FishPose.rodRise(from), 0.01)
		local later = FishPose.sample("bite", FishPose.BLEND, from, CAST, REEL)
		expect(FishPose.rodRise(later)).toBeNear(
			FishPose.rodRise(FishPose.target("bite", FishPose.BLEND, CAST, REEL)),
			0.01
		)
	end)
end)

describe("Fishing minigame is easier (owner 2026-12-10)", function()
	it("every fish has a wide, slow zone and misses are forgiven", function()
		for spotId, spot in Fish.spots do
			for _, fish in spot.fish do
				expect({ spotId, fish.id, fish.zone >= 0.18 }).toEqual({ spotId, fish.id, true })
				expect({ spotId, fish.id, fish.speed <= 0.85 }).toEqual({ spotId, fish.id, true })
			end
		end
		expect(Fish.MISSES >= 1).toBe(true)
		expect(Fish.ZONE_SHRINK >= 0.85).toBe(true)
		expect(Fish.CAST_LAND < 1).toBe(true)
	end)
end)

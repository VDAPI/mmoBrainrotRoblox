--!strict
local Test = require("./Test")
local HitFeel = require("../src/shared/Logic/HitFeel")
local HitFx = require("../src/shared/Data/HitFx")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("HitFeel (walka-B)", function()
	it("picks the row of a damage event", function()
		expect(HitFeel.tierOf({}, 10, false)).toBe("normal")
		expect(HitFeel.tierOf({ c = true }, 10, false)).toBe("strong")
		expect(HitFeel.tierOf({ c = true, kb = true }, 10, false)).toBe("kill")
		expect(HitFeel.tierOf({ kb = true }, 10, true)).toBe("hurt")
		expect(HitFeel.tierOf({ dot = true }, 10, false)).toBe(nil)
		expect(HitFeel.tierOf({}, 0, false)).toBe(nil)
	end)

	it("clamps the option to 0..feelMax", function()
		expect(HitFeel.feel(nil)).toBe(1)
		expect(HitFeel.feel(5)).toBe(HitFx.feelMax)
		expect(HitFeel.feel(-1)).toBe(0)
	end)

	it("never freezes under two frames, never over the cap, none at 0", function()
		local frame = 1 / 30
		expect(HitFeel.hitstop("normal", "sword1h", 1, nil, nil, frame) >= 2 * frame - 1e-9).toBe(true)
		expect(HitFeel.hitstop("normal", "sword1h", 1, nil, nil, 1 / 60)).toBe(HitFx.tiers.normal.hitstop)
		expect(HitFeel.hitstop("normal", "sword2h", 1, nil, nil, 1 / 60)).toBe(HitFx.tiers.normal.heavy)
		expect(HitFeel.hitstop("kill", nil, 1.5, nil, 0.5, 1 / 60)).toBe(HitFx.maxHitstop)
		expect(HitFeel.hitstop("kill", nil, 0, nil, nil, frame)).toBe(0)
		expect(HitFeel.hitstop("hurt", nil, 1, nil, nil, frame)).toBe(0)
		local quiet = HitFeel.hitstop("kill", nil, 1, HitFx.quietKill, nil, 1 / 120)
		expect(math.abs(quiet - HitFx.tiers.kill.hitstop * HitFx.quietKill) < 1e-9).toBe(true)
	end)

	it("a skill's ordinary hit stops for its weight, a critical or the kill for the larger of the two", function()
		local frame = 1 / 120
		expect(HitFeel.hitstop("normal", nil, 1, nil, 0.035, frame)).toBeNear(0.035, 1e-9) -- under the row's 0.04
		expect(HitFeel.hitstop("normal", nil, 1, nil, 0.12, frame)).toBeNear(0.12, 1e-9)
		expect(HitFeel.hitstop("normal", nil, 1, nil, 0, frame)).toBe(0) -- a helping skill
		expect(HitFeel.hitstop("strong", nil, 1, nil, 0.035, frame)).toBeNear(HitFx.tiers.strong.hitstop, 1e-9)
		expect(HitFeel.hitstop("strong", nil, 1, nil, 0.12, frame)).toBeNear(0.12, 1e-9)
		expect(HitFeel.hitstop("normal", nil, 0, nil, 0.12, frame)).toBe(0) -- the option off
	end)

	it("a body stops at most once in stopEvery s; a critical and the kill always stop it", function()
		expect(HitFeel.mayStop(nil, 5, false)).toBe(true)
		expect(HitFeel.mayStop(5, 5 + HitFx.stopEvery * 0.9, false)).toBe(false)
		expect(HitFeel.mayStop(5, 5 + HitFx.stopEvery * 0.9, true)).toBe(true)
		expect(HitFeel.mayStop(5, 5 + HitFx.stopEvery, false)).toBe(true)
	end)

	it("the flashes of the elements are softer than the white one and never flicker faster than twiceEvery", function()
		for id, e in HitFx.byElement do
			expect({ id, e.flash < HitFx.tiers.normal.flash, string.match(e.color, "^#%x%x%x%x%x%x$") ~= nil }).toEqual({
				id,
				true,
				true,
			})
			expect({ id, e.seconds > 0 and e.seconds <= 0.3, e.stop > 0, e.lean > 0 }).toEqual({ id, true, true, true })
		end
		expect(HitFx.twiceEvery >= 0.4 and HitFx.twiceGap < HitFx.twiceEvery).toBe(true)
	end)

	it("glows the edge only from minPct of max HP, quieter under the vignette's line", function()
		expect(HitFeel.hurtEdge(5, 100, 80, 1, 25)).toBe(nil)
		local light = HitFeel.hurtEdge(HitFx.hurt.minPct, 100, 80, 1, 25)
		local heavy = HitFeel.hurtEdge(HitFx.hurt.fullPct, 100, 60, 1, 25)
		assert(light and heavy, "edges")
		expect(math.abs(light.alpha - HitFx.hurt.low) < 1e-9).toBe(true)
		expect(math.abs(heavy.alpha - HitFx.hurt.high) < 1e-9).toBe(true)
		expect(heavy.shake > light.shake).toBe(true)
		local low = HitFeel.hurtEdge(HitFx.hurt.fullPct, 100, 20, 1.5, 25)
		assert(low, "low edge")
		expect(low.alpha <= HitFx.hurt.lowAlpha).toBe(true)
		expect(low.seconds).toBe(HitFx.hurt.lowSeconds)
		expect(HitFeel.hurtEdge(50, 100, 50, 0, 25)).toBe(nil)
	end)
end)

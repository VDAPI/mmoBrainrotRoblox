--!strict
-- Owner 2026-12-08 (POPRAWKI1 #13): pets wander round a still owner (Logic/PetWander).

local PetWander = require("../src/shared/Logic/PetWander")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local T = PetWander.TUNING

local function dist(ax: number, az: number, bx: number, bz: number): number
	return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
end

-- Walks the pet straight at its target at `speed` for `seconds` with a still owner at (0, 0).
local function run(brain: PetWander.Brain, x: number, z: number, seconds: number, speed: number)
	local modes: { [string]: number } = {}
	local dt = 1 / 30
	local far = 0
	for _ = 1, math.floor(seconds / dt) do
		local mode = PetWander.think(brain, dt, x, z, 0, 0, false, 2.6, 2.4)
		modes[mode] = (modes[mode] or 0) + 1
		if mode ~= "idle" then
			local dx, dz = brain.tx - x, brain.tz - z
			local d = math.sqrt(dx * dx + dz * dz)
			local step = math.min(d, speed * dt)
			if d > 0 then
				x += dx / d * step
				z += dz / d * step
			end
		end
		far = math.max(far, dist(x, z, 0, 0))
	end
	return modes, x, z, far
end

describe("PetWander", function()
	it("a grown pet keeps the gap the model had: to its owner's side and back, and out of the ring", function()
		local fox = PetWander.room(0.69, 2.02, 3.83, 1.5)
		-- its near edges stand where the model's stood
		expect(2.6 + fox.side - 0.69 / 2).toBeNear(2.6 - 0.46 / 2, 1e-9)
		expect(2.4 + fox.along - 3.83 / 2).toBeNear(2.4 - 3.83 / 1.5 / 2, 1e-9)
		local tuned = PetWander.tuned(fox)
		expect(tuned.ringMin).toBeNear(T.ringMin + fox.along, 1e-9)
		expect({ tuned.ringMax, tuned.leash, tuned.arrive }).toEqual({ T.ringMax, T.leash, T.arrive })
		expect(PetWander.tuned(PetWander.room(0, 0, 0, 1))).toEqual(table.clone(T))
		expect(PetWander.tuned(PetWander.room(20, 20, 20, 3)).ringMin < T.ringMax).toBe(true)
	end)

	it("follows the owner's side while the owner moves", function()
		local brain = PetWander.new(7)
		local mode = PetWander.think(brain, 0.1, 10, 10, 0, 0, true, 2.6, 2.4)
		expect(mode).toBe("follow")
		expect(brain.tx).toBe(2.6)
		expect(brain.tz).toBe(2.4)
		expect(brain.still).toBe(0)
	end)

	it("settles, then strolls round a still owner and stays inside the leash", function()
		local brain = PetWander.new(11)
		local modes, _, _, far = run(brain, 2.6, 2.4, 60, 4.2)
		expect((modes.walk or 0) > 0).toBe(true)
		expect((modes.idle or 0) > 0).toBe(true)
		expect(far <= T.leash).toBe(true)
	end)

	it("picks points of the ring, away from the pet", function()
		local brain = PetWander.new(3)
		for _ = 1, 200 do
			local x, z = PetWander.pick(brain, 3, 0, 0, 0)
			expect(x ~= nil and z ~= nil).toBe(true)
			local r = dist(x :: number, z :: number, 0, 0)
			expect(r).toBeBetween(T.ringMin - 1e-6, T.ringMax + 1e-6)
			expect(dist(x :: number, z :: number, 3, 0) >= 1.5).toBe(true)
		end
	end)

	it("never picks a refused point and waits when every point is refused", function()
		local brain = PetWander.new(5)
		local x = PetWander.pick(brain, 3, 0, 0, 0, function()
			return false
		end)
		expect(x).toBeNil()
		brain.mode = "idle"
		brain.wait = 0
		local mode = PetWander.think(brain, 0.1, 3, 0, 0, 0, false, 2.6, 2.4, function()
			return false
		end)
		expect(mode).toBe("idle")
		expect(brain.wait > 0).toBe(true)
	end)

	it("a pet left far from a still owner walks back", function()
		local brain = PetWander.new(9)
		brain.mode = "idle"
		brain.wait = 10
		local mode = PetWander.think(brain, 0.1, 20, 0, 0, 0, false, 2.6, 2.4)
		expect(mode).toBe("walk")
		expect(dist(brain.tx, brain.tz, 0, 0) <= T.ringMax + 1e-6).toBe(true)
	end)
end)

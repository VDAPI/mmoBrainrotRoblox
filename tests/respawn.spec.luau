--!strict
-- S22: where a dead character comes back (Logic/Respawn).

local Respawn = require("../src/shared/Logic/Respawn")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function spot(inside: boolean?, below: boolean?, blocked: boolean?, free: boolean?): Respawn.Spot
	return {
		inside = if inside == nil then true else inside,
		belowFloor = below == true,
		blocked = blocked == true,
		freeNearby = free == true,
	}
end

describe("Respawn.place", function()
	it("sends 'city' to the city from anywhere", function()
		expect(Respawn.place("grass", "city", spot())).toBe("city")
		expect(Respawn.place("dungeon", "city", spot())).toBe("city")
		expect(Respawn.place("cave", "city", spot(false, true))).toBe("city")
	end)

	it("brings 'here' back where the character fell", function()
		expect(Respawn.place("grass", "here", spot())).toBe("here")
		expect(Respawn.place("cave", "here", spot())).toBe("here")
		expect(Respawn.place("city", "here", spot())).toBe("here")
	end)

	it("uses the dungeon entrance in a dungeon", function()
		expect(Respawn.place("dungeon", "here", spot())).toBe("entrance")
	end)

	it("uses the nearest spawn point under or off the map", function()
		expect(Respawn.place("grass", "here", spot(true, true))).toBe("spawnPoint")
		expect(Respawn.place("snow", "here", spot(false))).toBe("spawnPoint")
	end)

	it("uses a free spot nearby in water or a wall, else the spawn point", function()
		expect(Respawn.place("grass", "here", spot(true, false, true, true))).toBe("here")
		expect(Respawn.place("grass", "here", spot(true, false, true, false))).toBe("spawnPoint")
	end)
end)

describe("Respawn.searchOffsets", function()
	it("stays within the radius, nearest first, all around", function()
		local offsets = Respawn.searchOffsets(20)
		expect(#offsets > 16).toBe(true)
		local last = 0
		for _, o in offsets do
			local d = math.sqrt(o[1] ^ 2 + o[2] ^ 2)
			expect(d <= 20 + 1e-9).toBe(true)
			expect(d >= last - 1e-9).toBe(true)
			last = d
		end
	end)
end)

describe("Respawn.hereCost (FIX 2026-10-15)", function()
	it("grows with the level, has a floor and is free in a dungeon", function()
		expect(Respawn.hereCost(1, "grass")).toBe(15)
		expect(Respawn.hereCost(20, "grass")).toBe(300)
		expect(Respawn.hereCost(100, "cave") > Respawn.hereCost(50, "cave")).toBe(true)
		expect(Respawn.hereCost(0, "grass") >= 10).toBe(true)
		expect(Respawn.hereCost(40, "dungeon")).toBe(0)
	end)
end)

describe("Respawn.atCountdownEnd (HUD R02)", function()
	it("rises at the pick when the player picked or no cleric can help", function()
		expect(Respawn.atCountdownEnd(true, false)).toBe("rise")
		expect(Respawn.atCountdownEnd(true, true)).toBe("rise")
		expect(Respawn.atCountdownEnd(false, false)).toBe("rise")
	end)

	it("waits for a cleric of the group while nothing was picked", function()
		expect(Respawn.atCountdownEnd(false, true)).toBe("wait")
	end)

	it("stays open near a cleric and in a boss fight with comebacks left", function()
		expect(Respawn.staysOpen(true, nil)).toBe(true)
		expect(Respawn.staysOpen(false, 2)).toBe(true)
		expect(Respawn.staysOpen(false, 0)).toBe(false)
		expect(Respawn.staysOpen(false, nil)).toBe(false)
	end)
end)

describe("Respawn.causeKey (HUD R02)", function()
	it("names a death with no attacker", function()
		expect(Respawn.causeKey("world")).toBe("death.cause.fall")
		expect(Respawn.causeKey("poison")).toBe("death.cause.poison")
		expect(Respawn.causeKey("burn")).toBe("death.cause.burn")
		expect(Respawn.causeKey("bleed")).toBe("death.cause.wounds")
		expect(Respawn.causeKey("admin")).toBe("death.cause.admin")
		expect(Respawn.causeKey("monster")).toBe("death.cause.unknown")
		expect(Respawn.causeKey(nil)).toBe("death.cause.unknown")
	end)

	it("a fall or an admin kill never names the last attacker", function()
		expect(Respawn.causeOnly("world")).toBe(true)
		expect(Respawn.causeOnly("admin")).toBe(true)
		expect(Respawn.causeOnly("poison")).toBe(false)
		expect(Respawn.causeOnly("monster")).toBe(false)
	end)
end)

--!strict
-- walka-F (audyt walka-smierc P1): the "Defeated by..." card (Logic/DeathRecap).

local DeathRecap = require("../src/shared/Logic/DeathRecap")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local CFG = { hits = 5, window = 10, levelGap = 5, crowd = 3 }

local function mob(at: number, amount: number, who: string?, extra: { [string]: any }?): DeathRecap.Hit
	local hit: any = {
		at = at,
		amount = amount,
		kind = "monster",
		who = who or "m1",
		nameKey = "monster.wolf.name",
		level = 10,
		rank = "normal",
	}
	for k, v in extra or {} do
		hit[k] = v
	end
	return hit
end

describe("DeathRecap.push", function()
	it("keeps at most `hits` blows, oldest dropped", function()
		local ring = {}
		for i = 1, 8 do
			DeathRecap.push(ring, mob(i, i), CFG)
		end
		expect(#ring).toBe(5)
		expect(ring[1].amount).toBe(4)
		expect(ring[5].amount).toBe(8)
	end)

	it("drops blows older than the window", function()
		local ring = {}
		DeathRecap.push(ring, mob(0, 1), CFG)
		DeathRecap.push(ring, mob(11, 2), CFG)
		expect(#ring).toBe(1)
		expect(ring[1].amount).toBe(2)
	end)
end)

describe("DeathRecap.build", function()
	it("names the attacker, the finishing blow and the seconds before death", function()
		local ring = { mob(100, 40), mob(102, 312.4, nil, { blowKey = "ability.rend.name" }) }
		local recap = DeathRecap.build(ring, 103, "monster", 10, CFG)
		expect(recap.kind).toBe("monster")
		expect(recap.nameKey).toBe("monster.wolf.name")
		expect(recap.blowKey).toBe("ability.rend.name")
		expect(recap.amount).toBe(312)
		expect(#recap.hits).toBe(2)
		expect(recap.hits[1].s).toBe(3)
		expect(recap.hits[2].k).toBe("ability.rend.name")
		expect(recap.tip).toBe("death.tip.potion")
	end)

	it("says to leave the circle after an area blow, before anything else", function()
		local ring = { mob(1, 50, nil, { rank = "elite", level = 30, area = true, blowKey = "ability.slam.name" }) }
		local recap = DeathRecap.build(ring, 2, "monster", 10, CFG)
		expect(recap.tip).toBe("death.tip.circle")
		expect((recap.hits[1] :: any).area).toBeNil()
	end)

	it("says come back later for a much higher level, party for an elite", function()
		local high = DeathRecap.build({ mob(1, 50, nil, { level = 16 }) }, 2, "monster", 10, CFG)
		expect(high.tip).toBe("death.tip.level")
		expect(high.gap).toBe(6)
		expect((high.tipArgs :: any).gap).toBe(6)
		local elite = DeathRecap.build({ mob(1, 50, nil, { rank = "elite", level = 12 }) }, 2, "monster", 10, CFG)
		expect(elite.tip).toBe("death.tip.party")
		expect(elite.gap).toBe(2)
	end)

	it("counts distinct attackers for the crowd tip", function()
		local ring = { mob(1, 5, "a"), mob(2, 5, "b"), mob(3, 5, "c") }
		expect(DeathRecap.build(ring, 4, "monster", 10, CFG).tip).toBe("death.tip.crowd")
	end)

	it("names the monster behind a finishing poison tick", function()
		local tick: DeathRecap.Hit = { at = 3, amount = 9, kind = "effect", blowKey = "effect.poison" }
		local recap = DeathRecap.build({ mob(1, 20), tick }, 3.5, "poison", 10, CFG)
		expect(recap.kind).toBe("effect")
		expect(recap.nameKey).toBe("monster.wolf.name")
		expect(recap.blowKey).toBe("effect.poison")
		expect(recap.tip).toBe("death.tip.effect")
	end)

	it("treats a world death with no blow as a fall", function()
		local recap = DeathRecap.build({}, 5, "world", 10, CFG)
		expect(recap.kind).toBe("fall")
		expect(recap.tip).toBe("death.tip.fall")
		expect(recap.amount).toBe(0)
		expect(recap.nameKey).toBeNil()
	end)

	it("ignores blows outside the window at death", function()
		local recap = DeathRecap.build({ mob(1, 20) }, 20, "admin", 10, CFG)
		expect(recap.kind).toBe("other")
		expect(#recap.hits).toBe(0)
	end)
end)

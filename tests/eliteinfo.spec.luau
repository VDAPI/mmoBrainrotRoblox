--!strict
-- Elites audit 2026-12-15: an Elite fights as its kind too, weaker than its Elite II (Data/MonsterAbilities.own, P3),
-- and what the target frame's "More ▸" tells about it (Logic/EliteInfo, P5).

local EliteInfo = require("../src/shared/Logic/EliteInfo")
local MonsterAbilities = require("../src/shared/Data/MonsterAbilities")
local Monsters = require("../src/shared/Data/Monsters")
local T = require("./Test")

T.describe("elites audit: the Elite's own ability (P3)", function()
	T.it("an Elite II uses its kind's ability as written, an Elite a weaker one, others none", function()
		local strong = MonsterAbilities.own("leap", "elite2") :: any
		local weak = MonsterAbilities.own("leap", "elite") :: any
		local k = MonsterAbilities.ELITE_OWN
		T.expect(strong).toBe(MonsterAbilities.get("leap"))
		T.expect(weak.id).toBe("leap")
		T.expect(math.abs(weak.damage - strong.damage * k.damage) < 1e-9).toBe(true)
		T.expect(math.abs(weak.windup - (strong.windup + k.windup)) < 1e-9).toBe(true)
		T.expect(weak.cooldown > strong.cooldown).toBe(true)
		T.expect(k.damage < 1).toBe(true)
		T.expect(MonsterAbilities.own("leap", "normal")).toBeNil()
		T.expect(MonsterAbilities.own(nil, "elite")).toBeNil()
	end)

	T.it("every kind with Elites and an ability has the weaker copy", function()
		for _, def in Monsters.list do
			if def.elites and def.ability then
				T.expect({ def.id, MonsterAbilities.own(def.ability, "elite") ~= nil }).toEqual({ def.id, true })
			end
		end
	end)
end)

T.describe("elites audit: More ▸ (P5)", function()
	T.it("an Elite: Heavy Blow then its kind's ability, the lock at level + 9", function()
		local info = EliteInfo.of("wolf", "elite", 8, nil) :: EliteInfo.Info
		T.expect(info.abilities).toEqual({ "heavyBlow", "leap" })
		T.expect(info.hitsUpTo).toBe(17)
		T.expect(info.stunMul).toBeNil()
		T.expect(info.rarePct > 0).toBe(true)
	end)

	T.it("an Elite II: its kit, halved stuns, the lock at level + 24, the server's cap first", function()
		local info = EliteInfo.of("wolf", "elite2", 22, nil) :: EliteInfo.Info
		T.expect(info.abilities[1]).toBe("crush")
		T.expect(table.find(info.abilities, "leap") ~= nil).toBe(true)
		T.expect(info.stunMul).toBe(0.5)
		T.expect(info.hitsUpTo).toBe(46)
		T.expect((EliteInfo.of("wolf", "elite2", 22, 40) :: EliteInfo.Info).hitsUpTo).toBe(40)
	end)

	T.it("nothing for ordinary monsters and bosses", function()
		T.expect(EliteInfo.of("wolf", "normal", 5, nil)).toBeNil()
		T.expect(EliteInfo.of("wolf", "boss", 5, nil)).toBeNil()
	end)
end)

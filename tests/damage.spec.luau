--!strict
local Combat = require("../src/shared/Data/Combat")
local Damage = require("../src/shared/Logic/Damage")
local MonsterStats = require("../src/shared/Logic/MonsterStats")
local Rng = require("../src/shared/Logic/Rng")
local T = require("./Test")

local function attacker(overrides: { [string]: any }?): Damage.Attacker
	local a: any = {
		level = 10,
		physAtk = 100,
		magAtk = 80,
		critChance = 0,
		critDmg = 150,
		accuracy = 0,
		lifesteal = 0,
	}
	for k, v in overrides or {} do
		a[k] = v
	end
	return a
end

local function defender(overrides: { [string]: any }?): Damage.Defender
	local d: any = { armor = 0, mres = 0, dodge = 0, res = {} }
	for k, v in overrides or {} do
		d[k] = v
	end
	return d
end

local PHYS: Damage.Params = { kind = "phys" }

T.describe("Damage", function()
	T.it("S77: Draw a Bead adds crit up to the cap", function()
		local sighted: Damage.Params = { kind = "phys", critAdd = 20 }
		T.expect(Damage.critChance(attacker({ critChance = 26 }), sighted, 0)).toBe(46)
		T.expect(Damage.critChance(attacker({ critChance = 55 }), sighted, 0)).toBe(60)
		T.expect(Damage.critChance(attacker({ critChance = 55 }), sighted, 6)).toBe(66)
		T.expect(Damage.critChance(attacker({ critChance = 62 }), sighted, 0)).toBe(62)
		T.expect(Damage.critChance(attacker({ critChance = 26 }), PHYS, 3)).toBe(29)

		local strong = attacker({ critDmg = 150 })
		local plain = Damage.computeDamage(strong, defender(), { kind = "phys", forceCrit = true }, Rng.new(7))
		local bead =
			Damage.computeDamage(strong, defender(), { kind = "phys", forceCrit = true, critDmgAdd = 30 }, Rng.new(7))
		T.expect(bead.amount).toBeNear(plain.amount * 1.2, 1)

		-- without the new fields: the formula before S77 on the same seed (one avoidance roll, the band, the crit)
		local a = attacker({ critChance = 30 })
		local rng, ref = Rng.new(11), Rng.new(11)
		for _ = 1, 50 do
			local r = Damage.computeDamage(a, defender(), PHYS, rng)
			ref:next()
			local amount = a.physAtk * ref:float(Combat.randomMin, Combat.randomMax)
			local crit = ref:chance(0.3)
			if crit then
				amount *= Damage.critMultiplier(a.critDmg, nil)
			end
			T.expect({ r.amount, r.crit }).toEqual({ math.max(Combat.minDamage, math.floor(amount + 0.5)), crit })
		end
	end)

	T.it("no defense: damage stays within the random band", function()
		local rng = Rng.new(1)
		for _ = 1, 200 do
			local r = Damage.computeDamage(attacker(), defender(), PHYS, rng)
			T.expect(r.amount).toBeBetween(92, 108)
			T.expect(r.dodged).toBe(false)
		end
	end)

	T.it("never negative, at least 1 on a hit", function()
		local rng = Rng.new(2)
		for _ = 1, 100 do
			local r = Damage.computeDamage(attacker({ physAtk = 0 }), defender({ armor = 1e6 }), PHYS, rng)
			T.expect(r.amount).toBe(1)
		end
		local r = Damage.computeDamage(attacker(), defender(), { kind = "phys", multiplier = -5 }, rng)
		T.expect(r.amount >= 1).toBe(true)
	end)

	T.it("reduction formula", function()
		T.expect(Damage.reduction(0, 10)).toBe(0)
		T.expect(Damage.reduction(600, 10)).toBeNear(600 / (600 + 400 + 200))
		T.expect(Damage.reduction(-50, 10)).toBe(0)
	end)

	T.it("higher attacker level pierces more defense", function()
		T.expect(Damage.reduction(500, 50) < Damage.reduction(500, 5)).toBe(true)
	end)

	T.it("armor pierce only lowers physical defense", function()
		local rngA, rngB = Rng.new(9), Rng.new(9)
		local plain = Damage.computeDamage(attacker(), defender({ armor = 300 }), PHYS, rngA)
		local pierced = Damage.computeDamage(attacker({ pierce = 50 }), defender({ armor = 300 }), PHYS, rngB)
		T.expect(pierced.amount > plain.amount).toBe(true)
		local magicA = Damage.computeDamage(attacker(), defender({ mres = 300 }), { kind = "magic" }, Rng.new(4))
		local magicB =
			Damage.computeDamage(attacker({ pierce = 50 }), defender({ mres = 300 }), { kind = "magic" }, Rng.new(4))
		T.expect(magicA.amount).toBe(magicB.amount)
	end)

	T.it("S62: defenseOf applies armour break, then pierce (cap 50), magic pierce on mres", function()
		T.expect(Damage.defenseOf("phys", attacker({ pierce = 20 }), defender({ armor = 1000 }), 30))
			.toBeNear(560, 1e-9)
		T.expect(Damage.defenseOf("phys", attacker({ pierce = 80 }), defender({ armor = 1000 }), 30))
			.toBeNear(350, 1e-9)
		local magic = Damage.defenseOf(
			"magic",
			attacker({ magicPierce = 20, pierce = 50 }),
			defender({ mres = 1000, armor = 1000 }),
			30
		)
		T.expect(magic).toBeNear(800, 1e-9)
	end)

	T.it("S62: critResist removes part of the crit bonus", function()
		T.expect(Damage.critMultiplier(150, 0)).toBeNear(1.5, 1e-9)
		T.expect(Damage.critMultiplier(150, 50)).toBeNear(1.25, 1e-9)
		T.expect(Damage.critMultiplier(175, 20)).toBeNear(1.6, 1e-9)
		T.expect(Damage.critMultiplier(150, 80)).toBeNear(1.25, 1e-9)
		T.expect(Damage.critMultiplier(90, nil)).toBeNear(1, 1e-9)
		local resisted = Damage.computeDamage(
			attacker(),
			defender({ critResist = 50 }),
			{ kind = "phys", forceCrit = true },
			Rng.new(5)
		)
		local full = Damage.computeDamage(attacker(), defender(), { kind = "phys", forceCrit = true }, Rng.new(5))
		T.expect(math.abs(resisted.amount / full.amount - 1.25 / 1.5) < 0.02).toBe(true)
	end)

	T.it("S62: skillDmg and basicDmg only with their flag", function()
		local function hit(a: Damage.Attacker, params: Damage.Params): number
			return Damage.computeDamage(a, defender(), params, Rng.new(11)).amount
		end
		local base = hit(attacker(), { kind = "phys" })
		T.expect(hit(attacker({ skillDmg = 10 }), { kind = "phys" })).toBe(base)
		T.expect(math.abs(hit(attacker({ skillDmg = 10 }), { kind = "phys", isSkill = true }) - base * 1.1) <= 1)
			.toBe(true)
		T.expect(hit(attacker({ basicDmg = 10 }), { kind = "phys" })).toBe(base)
		T.expect(math.abs(hit(attacker({ basicDmg = 10 }), { kind = "phys", basic = true }) - base * 1.1) <= 1)
			.toBe(true)
		T.expect(hit(attacker({ basicDmg = 10 }), { kind = "phys", isSkill = true })).toBe(base)
	end)

	T.it("crits multiply by critDmg", function()
		local rng = Rng.new(3)
		local r = Damage.computeDamage(attacker({ critChance = 100, critDmg = 200 }), defender(), PHYS, rng)
		T.expect(r.crit).toBe(true)
		T.expect(r.amount).toBeBetween(184, 216)
		local noCrit = Damage.computeDamage(
			attacker({ critChance = 100 }),
			defender(),
			{ kind = "phys", canCrit = false },
			Rng.new(3)
		)
		T.expect(noCrit.crit).toBe(false)
	end)

	T.it("dodge chance is capped at 30% and reduced by accuracy", function()
		T.expect(Damage.dodgeChance(80, 0)).toBeNear(0.3)
		T.expect(Damage.dodgeChance(20, 5)).toBeNear(0.15)
		T.expect(Damage.dodgeChance(5, 20)).toBe(0)
		local rng = Rng.new(5)
		local dodged = 0
		for _ = 1, 4000 do
			if Damage.computeDamage(attacker(), defender({ dodge = 100 }), PHYS, rng).dodged then
				dodged += 1
			end
		end
		T.expect(dodged / 4000).toBeNear(0.3, 0.03)
	end)

	T.it("avoidance: dodge, miss and block share dodgeCap + avoidBonus (S61)", function()
		local d, m, b = Damage.avoidance(80, 0, 15)
		T.expect(d).toBeNear(0.30)
		T.expect(m).toBeNear(0.10)
		T.expect(b).toBe(0)
		T.expect((Damage.avoidance(20, 5))).toBeNear(0.15)
		local _, capped = Damage.avoidance(0, 0, 50)
		T.expect(capped).toBeNear(0.15)
		local _, _, block = Damage.avoidance(30, 0, 15, 20)
		T.expect(block).toBe(0)
	end)

	T.it("misfortune: misses count as dodges, never with canDodge=false (S61)", function()
		local rng = Rng.new(11)
		for _ = 1, 200 do
			local r = Damage.computeDamage(
				attacker(),
				defender(),
				{ kind = "phys", canDodge = false, miss = 100 } :: Damage.Params,
				rng
			)
			T.expect(r.dodged).toBe(false)
			T.expect(r.amount > 0).toBe(true)
		end
		local missed = 0
		for _ = 1, 4000 do
			local r = Damage.computeDamage(attacker(), defender(), { kind = "phys", miss = 15 } :: Damage.Params, rng)
			if r.missed then
				missed += 1
				T.expect(r.dodged).toBe(true)
				T.expect(r.amount).toBe(0)
			end
		end
		T.expect(missed / 4000).toBeNear(0.15, 0.03)
	end)

	T.it("miss nil and miss 0 roll the same sequence (S61)", function()
		local a, b = Rng.new(21), Rng.new(21)
		for _ = 1, 200 do
			local x = Damage.computeDamage(attacker({ critChance = 20 }), defender({ dodge = 30 }), PHYS, a)
			local y = Damage.computeDamage(
				attacker({ critChance = 20 }),
				defender({ dodge = 30 }),
				{ kind = "phys", miss = 0 } :: Damage.Params,
				b
			)
			T.expect({ x.dodged, x.amount, x.crit }).toEqual({ y.dodged, y.amount, y.crit })
		end
	end)

	T.it("dodged attacks deal 0 and canDodge=false always hits", function()
		local rng = Rng.new(6)
		local seenDodge = false
		for _ = 1, 100 do
			local r = Damage.computeDamage(attacker(), defender({ dodge = 30 }), PHYS, rng)
			if r.dodged then
				seenDodge = true
				T.expect(r.amount).toBe(0)
			end
			local sure =
				Damage.computeDamage(attacker(), defender({ dodge = 30 }), { kind = "phys", canDodge = false }, rng)
			T.expect(sure.dodged).toBe(false)
		end
		T.expect(seenDodge).toBe(true)
	end)

	T.it("element resistance is capped at 75%", function()
		local r = Damage.computeDamage(
			attacker(),
			defender({ res = { resFire = 200 } }),
			{ kind = "magic", element = "fire", canDodge = false },
			Rng.new(8)
		)
		-- magAtk 80 x 0.25 x random
		T.expect(r.amount).toBeBetween(18, 22)
		T.expect(r.element).toBe("fire")
	end)

	T.it("PvP modifier is 0.6 x the level multiplier (2026-12-15 pvp_balans)", function()
		local a = Damage.computeDamage(attacker(), defender(), PHYS, Rng.new(10))
		local b = Damage.computeDamage(attacker(), defender(), { kind = "phys", pvp = true }, Rng.new(10))
		T.expect(b.amount).toBeNear(a.amount * 0.6 * Damage.pvpLevelMul(10), 1)
	end)

	T.it("lifesteal is a share of the final damage, capped at 15%", function()
		local r = Damage.computeDamage(
			attacker({ lifesteal = 50 }),
			defender(),
			{ kind = "phys", canDodge = false },
			Rng.new(11)
		)
		T.expect(r.lifesteal).toBe(math.floor(r.amount * 0.15))
	end)

	T.it("lifestealOf: share of the final amount (CombatService recomputes it after its multipliers)", function()
		T.expect(Damage.lifestealOf(200, 10)).toBe(20)
		T.expect(Damage.lifestealOf(200, 50)).toBe(30) -- cap 15
		T.expect(Damage.lifestealOf(0, 10)).toBe(0) -- an invulnerable target heals nothing
		T.expect(Damage.lifestealOf(200, 10, true)).toBe(math.floor(20 * Combat.pvp.lifesteal))
		T.expect(Damage.lifestealOf(200, nil)).toBe(0)
	end)

	T.it("a player's armour counts x Combat.playerArmorMul (owner 2026-12-11), never below 0", function()
		T.expect(Damage.playerArmor(100)).toBe(100 * Combat.playerArmorMul)
		T.expect(Damage.playerArmor(-5)).toBe(0)
		T.expect(Combat.playerArmorMul >= 1).toBe(true)
	end)

	T.it(
		"monster hits on a player x physTaken; PvP uses Combat.pvp.armor and no physTaken (owner 2026-12-11)",
		function()
			local _, d = Damage.fromStats(50, { armor = 600 })
			T.expect(d.physTaken).toBe(Combat.monsterAtkArmourComp)
			local a = { level = 50, physAtk = 500, magAtk = 0, critChance = 0, critDmg = 150, accuracy = 0 } :: any
			local pve = Damage.computeDamage(a, d, { kind = "phys", canDodge = false, canCrit = false }, Rng.new(3))
			local raw = 500 * (1 - Damage.reduction(600 * Combat.playerArmorMul, 50)) * Combat.monsterAtkArmourComp
			T.expect(pve.amount / raw > 0.9 and pve.amount / raw < 1.1).toBe(true)
			local pvp =
				Damage.computeDamage(a, d, { kind = "phys", canDodge = false, canCrit = false, pvp = true }, Rng.new(3))
			local rawPvp = 500 * (1 - Damage.reduction(600 * Combat.pvp.armor, 50)) * Damage.pvpModifier(50)
			T.expect(pvp.amount / rawPvp > 0.9 and pvp.amount / rawPvp < 1.1).toBe(true)
		end
	)

	T.it("fromStats maps StatCalc values", function()
		local a, d = Damage.fromStats(7, { physAtk = 12, armor = 30, resIce = 10 })
		T.expect(a.level).toBe(7)
		T.expect(a.physAtk).toBe(12)
		T.expect(d.armor).toBe(Damage.playerArmor(30))
		T.expect((d.res :: any).resIce).toBe(10)
		T.expect(d.level).toBe(7)
	end)

	-- walka-E (owner 2026-12-15): from 3 levels, +6 % damage and +3 % crit a level (was from 6, +10 % / +5 %)
	T.it("level advantage: +6 % damage and +3 % crit per level from 3 levels on, both ways, capped", function()
		local mul, crit = Damage.levelGap(20, 18)
		T.expect(mul).toBe(1)
		T.expect(crit).toBe(0)
		mul, crit = Damage.levelGap(20, 17)
		T.expect(mul).toBeNear(1.06)
		T.expect(crit).toBe(3)
		mul, crit = Damage.levelGap(20, 15)
		T.expect(mul).toBeNear(1.18)
		T.expect(crit).toBe(9)
		mul, crit = Damage.levelGap(14, 20)
		T.expect(mul).toBe(1)
		T.expect(crit).toBe(0)
		mul, crit = Damage.levelGap(100, 1)
		T.expect(mul).toBeNear(1 + Combat.levelGapMaxSteps * Combat.levelGapDmg)
		T.expect(crit).toBe(Combat.levelGapMaxSteps * Combat.levelGapCrit)
		T.expect(Damage.levelGap(50, nil)).toBe(1)
	end)

	T.it("level advantage raises the damage of a hit", function()
		local noCrit: Damage.Params = { kind = "phys", canCrit = false }
		local even = Damage.computeDamage(attacker(), defender({ level = 10 }), noCrit, Rng.new(21))
		local ahead = Damage.computeDamage(attacker({ level = 15 }), defender({ level = 10 }), noCrit, Rng.new(21))
		-- same rolls and no armor, so only the rounding differs (walka-E: 5 levels = 3 steps of 6 %)
		T.expect(ahead.amount).toBeNear(even.amount * 1.18, 1)
	end)

	-- S134e: the owner's Elite II L66 against his Mage L48 (the rule works monster -> player too), and a lethal blow
	-- (canCrit = false) never crits even with the full gap crit of +50 %
	T.it("S134e: levelGap(66, 48) = (1.6, 30) and (1, 0) the other way; canCrit = false never crits", function()
		local mul, crit = Damage.levelGap(66, 48)
		T.expect(mul).toBeNear(1 + Combat.levelGapMaxSteps * Combat.levelGapDmg) -- walka-E: the cap, +60 %
		T.expect(crit).toBe(Combat.levelGapMaxSteps * Combat.levelGapCrit)
		mul, crit = Damage.levelGap(48, 66)
		T.expect(mul).toBe(1)
		T.expect(crit).toBe(0)
		local monster = attacker({ level = 66, critChance = 50 })
		local player = defender({ level = 48 })
		local rng = Rng.new(5)
		local crits = 0
		for _ = 1, 200 do
			if
				Damage.computeDamage(monster, player, { kind = "phys", canCrit = false, canDodge = false }, rng).crit
			then
				crits += 1
			end
		end
		T.expect(crits).toBe(0)
		local any = 0
		for _ = 1, 200 do
			if Damage.computeDamage(monster, player, { kind = "phys", canDodge = false }, rng).crit then
				any += 1
			end
		end
		T.expect(any > 0).toBe(true)
	end)
end)

T.describe("MonsterStats", function()
	local kind: MonsterStats.Kind = { hpMul = 1, atkMul = 1, defMul = 1, speed = 1, attack = "melee" }

	T.it("base formulas", function()
		local s = MonsterStats.compute(kind, 10, "normal")
		T.expect(s.level).toBe(10)
		local hp = Combat.monsterHpBase + Combat.monsterHpComp * Combat.monsterHpFactor * 10 ^ Combat.monsterHpExponent
		T.expect(s.maxHp).toBe(math.floor(hp * Combat.variants.normal.hpMul + 0.5)) -- walka-E: ordinary x0.7
		T.expect(s.attack).toBeNear(Combat.monsterAtkBase + Combat.monsterAtkFactor * 10 ^ Combat.monsterAtkExponent)
		T.expect(s.armor).toBe(Combat.monsterArmorPerLevel * 10)
		T.expect(s.mres).toBe(Combat.monsterMresPerLevel * 10)
		T.expect(s.dodge).toBe(0)
		T.expect(s.family).toBe(nil)
		T.expect(s.attackInterval).toBeNear(Combat.monsterAttackInterval)
		T.expect(s.range).toBe(7)
		T.expect(s.aggroRange).toBe(Combat.variants.normal.aggroRange)
	end)

	T.it("variants add levels and multiply", function()
		local normal = MonsterStats.compute(kind, 10, "normal")
		local elite = MonsterStats.compute(kind, 10, "elite")
		local elite2 = MonsterStats.compute(kind, 10, "elite2")
		T.expect(elite.level).toBe(12)
		T.expect(elite2.level).toBe(14)
		local e, e2 = Combat.variants.elite, Combat.variants.elite2
		T.expect(elite.maxHp).toBe(math.floor(MonsterStats.baseHp(12) * e.hpMul + 0.5))
		T.expect(elite2.maxHp).toBe(math.floor(MonsterStats.baseHp(14) * e2.hpMul + 0.5))
		T.expect(elite.attack).toBeNear(MonsterStats.baseAttack(12) * e.dmgMul)
		T.expect(elite2.attack).toBeNear(MonsterStats.baseAttack(14) * e2.dmgMul)
		T.expect(normal.attack > MonsterStats.compute(kind, 10, "normal", 4).attack).toBe(true)
		T.expect({ normal.scale, elite.scale, elite2.scale }).toEqual({ 1, 1.25, 1.5 })
		T.expect(elite.aggroRange).toBe(Combat.variants.elite.aggroRange)
	end)

	T.it("kind multipliers apply", function()
		local tough = MonsterStats.compute({
			hpMul = 2,
			atkMul = 0.5,
			defMul = 3,
			mresMul = 2,
			dodge = 12,
			family = "undead",
			speed = 2,
			attack = "ranged",
			range = 28,
		}, 20, "normal")
		T.expect(tough.maxHp).toBe(math.floor(MonsterStats.baseHp(20) * 2 * Combat.variants.normal.hpMul + 0.5))
		T.expect(tough.attack).toBeNear(MonsterStats.baseAttack(20) * 0.5)
		T.expect(tough.armor).toBe(Combat.monsterArmorPerLevel * 20 * 3)
		T.expect(tough.mres).toBe(Combat.monsterMresPerLevel * 20 * 2)
		T.expect(tough.dodge).toBe(12)
		T.expect(tough.family).toBe("undead")
		T.expect(MonsterStats.asDefender(tough).dodge).toBe(12)
		local agile =
			MonsterStats.compute({ hpMul = 1, atkMul = 1, defMul = 1, dodge = 80, speed = 1, attack = "melee" }, 5)
		T.expect(agile.dodge).toBe(Combat.dodgeCap)
		T.expect(tough.attackInterval).toBeNear(Combat.monsterAttackInterval / 2)
		T.expect(tough.range).toBe(28)
	end)

	T.it("S66: monster defence stops the STATY 7 share at levels 20-100", function()
		for _, L in { 20, 50, 100 } do
			local plain = MonsterStats.compute(kind, L)
			local armored = MonsterStats.compute(
				{ hpMul = 1, atkMul = 1, defMul = 1.8, mresMul = 1.8, speed = 1, attack = "melee" },
				L
			)
			T.expect(Damage.reduction(plain.armor, L)).toBeBetween(0.15, 0.21)
			T.expect(Damage.reduction(armored.armor, L)).toBeBetween(0.25, 0.33)
			T.expect(Damage.reduction(plain.mres, L)).toBeBetween(0.12, 0.17)
			T.expect(Damage.reduction(armored.mres, L)).toBeBetween(0.21, 0.27)
		end
	end)

	T.it("S66: monsters dodge only basic attacks", function()
		T.expect(Damage.paramsVsMonster(PHYS, true)).toBe(PHYS)
		local skill = Damage.paramsVsMonster(PHYS, false)
		T.expect(skill.canDodge).toBe(false)
		T.expect(PHYS.canDodge).toBe(nil)
		local locked: Damage.Params = { kind = "phys", canDodge = false }
		T.expect(Damage.paramsVsMonster(locked, false)).toBe(locked)
		local agile = defender({ dodge = 15 })
		local rng = Rng.new(66)
		local basic, skills, aimed = 0, 0, 0
		for _ = 1, 4000 do
			if Damage.computeDamage(attacker(), agile, Damage.paramsVsMonster(PHYS, true), rng).dodged then
				basic += 1
			end
			if Damage.computeDamage(attacker(), agile, Damage.paramsVsMonster(PHYS, false), rng).dodged then
				skills += 1
			end
			if
				Damage.computeDamage(attacker({ accuracy = 15 }), agile, Damage.paramsVsMonster(PHYS, true), rng).dodged
			then
				aimed += 1
			end
		end
		T.expect(basic / 4000).toBeNear(0.15, 0.03)
		T.expect(skills).toBe(0)
		T.expect(aimed).toBe(0)
	end)

	T.it("S66: FightSim.dps loses the dodge on the basic attack share only", function()
		local Balance = require("./Balance")
		local FightSim = require("../src/shared/Logic/FightSim")
		local base = Balance.player("Warrior", 20)
		local values = table.clone(base.values)
		values.accuracy, values.basicDmg, values.skillDmg = 0, 0, 0
		local p: any = table.clone(base)
		p.values = values
		local m: any = table.clone(MonsterStats.compute(kind, 20))
		local agile: any = table.clone(m)
		agile.dodge = 15
		T.expect(FightSim.dps(p, agile, 1.2) / FightSim.dps(p, m, 1.2)).toBeNear(0.875, 0.001)
		T.expect(FightSim.dps(p, agile, 1) / FightSim.dps(p, m, 1)).toBeNear(0.85, 0.001)
		values.accuracy = 15
		T.expect(FightSim.dps(p, agile, 1.2) / FightSim.dps(p, m, 1.2)).toBeNear(1, 0.001)
	end)

	T.it("rejects unknown variants", function()
		T.expect(function()
			MonsterStats.compute(kind, 1, "mythic" :: any)
		end).toThrow("unknown variant")
	end)

	T.it("gold follows DESIGN §5.5", function()
		-- walka-E: ordinary monsters pay x0.3 (Combat.goldVariantMultiplier.normal; they fall ~3.4x more often)
		T.expect(MonsterStats.gold(10, "normal", 0)).toBe(6) -- 10 x 3 x 0.7 x 0.3
		T.expect(MonsterStats.gold(10, "normal", 1)).toBe(12) -- 10 x 3 x 1.3 x 0.3
		T.expect(MonsterStats.gold(10, "elite", 0.5)).toBe(120)
		T.expect(MonsterStats.gold(10, "elite2", 0.5)).toBe(360)
	end)

	T.it("gold scales with variant and roll", function()
		local low = MonsterStats.gold(10, "normal", 0)
		local high = MonsterStats.gold(10, "normal", 1)
		T.expect(high > low).toBe(true)
		T.expect(MonsterStats.gold(10, "elite2", 0.5) > MonsterStats.gold(10, "elite", 0.5)).toBe(true)
		T.expect(MonsterStats.gold(1, "normal", 0) >= 1).toBe(true)
	end)

	T.it("weak monsters leave strong players alone", function()
		T.expect(MonsterStats.isAggressiveTowards(5, 19)).toBe(true)
		T.expect(MonsterStats.isAggressiveTowards(5, 20)).toBe(false)
	end)

	T.it("S63: dotBase, PvP lifesteal and resistance", function()
		local rng = Rng.new(11)
		for _ = 1, 50 do
			local r = Damage.computeDamage(attacker({ lifesteal = 10 }), defender(), PHYS, rng)
			T.expect(r.dotBase).toBe(r.amount)
			T.expect(r.lifesteal).toBe(math.floor(r.amount * 10 / 100))
		end
		for _ = 1, 50 do
			local r = Damage.computeDamage(attacker({ lifesteal = 10 }), defender(), { kind = "phys", pvp = true }, rng)
			T.expect(r.lifesteal).toBe(math.floor(math.floor(r.amount * 10 / 100) * Combat.pvp.lifesteal))
			T.expect(math.abs(r.amount - (r.dotBase :: number) * Damage.pvpModifier(10)) <= 1).toBe(true)
		end
		for _ = 1, 300 do
			local r = Damage.computeDamage(attacker(), defender({ dodge = 30 }), PHYS, rng)
			if r.dodged then
				T.expect(r.dotBase).toBe(0)
			end
		end
		T.expect(Damage.resMul(0)).toBe(1)
		T.expect(Damage.resMul(30)).toBeNear(0.7)
		T.expect(Damage.resMul(90)).toBeNear(0.25)
		T.expect(Damage.resMul(-10)).toBe(1)
	end)

	T.it("S63: armour break on players", function()
		T.expect(Damage.pvpArmorBreak(5, 5)).toBe(15)
		T.expect(Damage.pvpArmorBreak(5, 2)).toBe(10)
		T.expect(Damage.pvpArmorBreak(9.4, 3)).toBeNear(28.2)
		T.expect(Damage.pvpArmorBreak(20, 3)).toBe(40)
		T.expect(Damage.pvpArmorBreak(5, 0)).toBe(0)
	end)
end)

T.describe("Damage: block and protection (S64)", function()
	local EffectStack = require("../src/shared/Logic/EffectStack")

	T.it("avoidance: the block is capped and cut last", function()
		local _, _, b0 = Damage.avoidance(0, 0, 0, 40)
		T.expect(b0).toBeNear(0.25)
		local d1, m1, b1 = Damage.avoidance(30, 0, 15, 25)
		T.expect(d1).toBeNear(0.30)
		T.expect(m1).toBeNear(0.10)
		T.expect(b1).toBe(0)
		local d2, m2, b2 = Damage.avoidance(10, 0, 0, 25)
		T.expect(d2).toBeNear(0.10)
		T.expect(m2).toBe(0)
		T.expect(b2).toBeNear(0.25)
		local d3, m3, b3 = Damage.avoidance(20, 0, 15, 25)
		T.expect(d3).toBeNear(0.20)
		T.expect(m3).toBeNear(0.15)
		T.expect(b3).toBeNear(0.05)
	end)

	T.it("never blocks a hit that cannot be dodged", function()
		local rng = Rng.new(31)
		for _ = 1, 200 do
			local r = Damage.computeDamage(
				attacker(),
				defender(),
				{ kind = "phys", canDodge = false, block = 100 } :: Damage.Params,
				rng
			)
			T.expect(r.blocked == true).toBe(false)
			T.expect(r.amount > 0).toBe(true)
		end
	end)

	T.it("blocks about the chance, with nothing landing", function()
		local rng = Rng.new(32)
		local blocked = 0
		for _ = 1, 4000 do
			local r = Damage.computeDamage(attacker(), defender(), { kind = "phys", block = 25 } :: Damage.Params, rng)
			if r.blocked then
				blocked += 1
				T.expect(r.dodged).toBe(true)
				T.expect(r.amount).toBe(0)
				T.expect(r.missed).toBe(false)
			end
		end
		T.expect(blocked / 4000).toBeNear(0.25, 0.03)
	end)

	T.it("block nil and block 0 roll the same sequence", function()
		local a, b = Rng.new(33), Rng.new(33)
		for _ = 1, 200 do
			local x = Damage.computeDamage(attacker({ critChance = 20 }), defender({ dodge = 30 }), PHYS, a)
			local y = Damage.computeDamage(
				attacker({ critChance = 20 }),
				defender({ dodge = 30 }),
				{ kind = "phys", block = 0 } :: Damage.Params,
				b
			)
			T.expect({ x.dodged, x.amount, x.crit }).toEqual({ y.dodged, y.amount, y.crit })
		end
	end)

	T.it("guard picks the protection of the blow", function()
		T.expect(Damage.guard("melee", 12, 30)).toBe(12)
		T.expect(Damage.guard("ranged", 12, 30)).toBe(30)
		T.expect(Damage.guard(nil, 12, 30)).toBe(0)
	end)

	T.it("protection multiplies with other reduction under the cap", function()
		T.expect(EffectStack.reduction({
			{ category = "own", value = 30, at = 0 },
			{ category = "allyGuard", value = 15, at = 0 },
		})).toBeNear(40.5)
		T.expect(EffectStack.reduction({
			{ category = "own", value = 30, at = 0 },
			{ category = "allyGuard", value = 15, at = 0 },
			{ category = "own", value = 60, at = 0 },
		})).toBe(75)
	end)
end)

T.describe("Damage: family and class lines (S67)", function()
	T.it("class lines and family resistance with their caps", function()
		T.expect(Damage.classLineMul(50, 0)).toBeNear(1.2, 1e-9)
		T.expect(Damage.classLineMul(0, 50)).toBeNear(0.8, 1e-9)
		T.expect(Damage.classLineMul(10, 10)).toBeNear(0.99, 1e-9)
		T.expect(Damage.familyResMul(45)).toBeNear(0.7, 1e-9)
		T.expect(Damage.familyResMul(-5)).toBeNear(1, 1e-9)
		T.expect(Combat.familyResCap).toBe(30)
		T.expect(Combat.classLineCap).toBe(20)
	end)
end)

-- S71 (ROZWOJ 14.1, STATY 6): a counter (Requital, Swordplay, Counterattack) is the class's basic attack: CombatService
-- tryCounter takes its kind (basicParams) and style (basicAttackProfile) from Classes.basicAttack.
T.describe("Damage: counters use the class basic attack (S71)", function()
	local Classes = require("../src/shared/Data/Classes")
	T.it("Cleric counters with magic in melee, Warrior with physical blows", function()
		local cleric = (Classes.get("Cleric") :: any).basicAttack
		T.expect({ cleric.kind, cleric.style, cleric.ranged }).toEqual({ "magic", "melee", false })
		local warrior = (Classes.get("Warrior") :: any).basicAttack
		T.expect({ warrior.kind, warrior.style, warrior.ranged }).toEqual({ "phys", "melee", false })
	end)
end)

return nil

--!strict
-- Hunter A, the Trapper (zespol/drzewka/lowca/A/PROJEKT.md §2, WDROZENIE P3): Hunter's Snare lands by itself under the
-- nearest group (a hand-picked point wins), "your snares" = Hunter's Snare + Frost Trap + Snarefield, and the snare
-- hooks (Logic/HunterSnare) act only above 0.

local HunterRules = require("../src/shared/Data/HunterRules")
local HunterSnare = require("../src/shared/Logic/HunterSnare")
local SkillAim = require("../src/shared/Logic/SkillAim")
local SkillData = require("../src/shared/Data/Skills")
local T = require("./Test")

local Snare = HunterRules.Snare

local function def(id: string): any
	return SkillData.get(id) :: any
end

T.describe("Hunter's Snare: the skill (Hunter A P3)", function()
	T.it("is a trap of both weapons that aims at a group and roots 2 s (a slow on bosses)", function()
		local skill = def("huntersSnare")
		T.expect(skill ~= nil).toBe(true)
		T.expect(skill.type).toBe("trap")
		T.expect(skill.target).toBe("point")
		T.expect(skill.autoAim).toBe("cluster")
		T.expect(skill.pool).toBeNil() -- in no weapon pool: both weapons
		local root = skill.effects[1]
		T.expect(root.kind).toBe("root")
		T.expect(root.duration).toBe(Snare.root)
		T.expect(root.duration).toBe(2)
		T.expect(root.bossSlow ~= nil).toBe(true)
	end)
	T.it('"your snares" are Hunter\'s Snare, Frost Trap and Snarefield only', function()
		T.expect(HunterSnare.isOwn("huntersSnare")).toBe(true)
		T.expect(HunterSnare.isOwn("frostTrap")).toBe(true)
		T.expect(HunterSnare.isOwn("snarefield")).toBe(true)
		T.expect(HunterSnare.isOwn("venomSnare")).toBe(false)
		T.expect(HunterSnare.isOwn("disengage")).toBe(false)
	end)
	T.it("every snare hook is reserved for P3", function()
		for _, id in
			{ "snareBlast", "snareChain", "snareLure", "snareRing", "snareMobile", "snareFortress", "snareTriple" }
		do
			T.expect(HunterRules.HOOKS[id]).toBe("P3")
		end
	end)
end)

T.describe("Hunter's Snare: aiming at the nearest group", function()
	T.it("a tap aims at the group, a held key at the player's point", function()
		local function src(manual: boolean, group: boolean): string
			return SkillAim.source({
				kind = "trap",
				mode = "point",
				manual = manual,
				target = true,
				nearest = true,
				autoAim = "cluster",
				group = group,
			})
		end
		T.expect(src(false, true)).toBe("cluster")
		T.expect(src(true, true)).toBe("manual")
		-- nobody near: the usual tap rules
		T.expect(src(false, false)).toBe("target")
		-- other traps never aim at a group
		T.expect(SkillAim.source({ kind = "trap", mode = "point", manual = false, target = true, nearest = true }))
			.toBe("target")
	end)
	T.it("picks the largest group, not the nearest lone enemy", function()
		local p = HunterSnare.clusterPoint({
			{ x = 3, z = 0 },
			{ x = 0, z = 20 },
			{ x = 2, z = 20 },
			{ x = -2, z = 20 },
		}, 30, 8)
		assert(p, "a point")
		T.expect(p.x).toBeNear(0, 1e-6)
		T.expect(p.z).toBeNear(20, 1e-6)
	end)
	T.it("a tie goes to the nearer group; nobody in reach gives nil", function()
		local p = HunterSnare.clusterPoint({ { x = 5, z = 0 }, { x = -25, z = 0 } }, 30, 8)
		assert(p, "a point")
		T.expect(p.x).toBeNear(5, 1e-6)
		T.expect(HunterSnare.clusterPoint({}, 30, 8)).toBeNil()
		T.expect(HunterSnare.clusterPoint({ { x = 0, z = 60 } }, 30, 8)).toBeNil()
	end)
	T.it("a group past the range is pulled back to the range", function()
		local p = HunterSnare.clusterPoint({ { x = 34, z = 0 }, { x = 36, z = 0 } }, 30, 8)
		assert(p, "a point")
		T.expect(p.x).toBeNear(30, 1e-6)
		T.expect(p.z).toBeNear(0, 1e-6)
	end)
end)

T.describe("Hunter's Snare: the snare hooks", function()
	T.it("without hooks the snares lie as the skill says", function()
		local n, r, regrow = HunterSnare.layout("huntersSnare", {})
		T.expect(n).toBeNil()
		T.expect(r).toBe(0)
		T.expect(regrow).toBe(false)
		T.expect(HunterSnare.blastPercent(0, 40)).toBe(0)
		T.expect(HunterSnare.fortressGuard(0, true)).toBe(0)
		T.expect(HunterSnare.ringMul(0, false)).toBe(1)
	end)
	T.it("Dense Snares: Hunter's Snare lays 3 in a small ring; other snares unchanged", function()
		local n, r, regrow = HunterSnare.layout("huntersSnare", { snareTriple = Snare.denseCount })
		T.expect(n).toBe(3)
		T.expect(r).toBe(Snare.denseSpread)
		T.expect(regrow).toBe(false)
		T.expect((HunterSnare.layout("frostTrap", { snareTriple = 3 }))).toBeNil()
	end)
	T.it("Killing Field (keystone): a ring of 5 regrowing snares, -25% outside the ring", function()
		local n, r, regrow = HunterSnare.layout("huntersSnare", { snareRing = 1, snareTriple = 3 })
		T.expect(n).toBe(5)
		T.expect(r).toBe(Snare.ringRadius)
		T.expect(regrow).toBe(true)
		T.expect((HunterSnare.layout("snarefield", { snareRing = 1 }))).toBe(5)
		T.expect((HunterSnare.layout("frostTrap", { snareRing = 1 }))).toBeNil()
		local rings = { { x = 0, z = 0, radius = Snare.ringRadius + 4 } }
		T.expect(HunterSnare.inRing(5, 5, rings)).toBe(true)
		T.expect(HunterSnare.inRing(20, 0, rings)).toBe(false)
		T.expect(HunterSnare.ringMul(1, true)).toBe(1)
		T.expect(HunterSnare.ringMul(1, false)).toBeNear(0.75, 1e-9)
	end)
	T.it("Blast Snares: % of the snare's hit, of the base without damage", function()
		T.expect(HunterSnare.blastPercent(60, 50)).toBeNear(30, 1e-9)
		T.expect(HunterSnare.blastPercent(60, nil)).toBeNear(Snare.blastBase * 0.6, 1e-9)
	end)
	T.it("Snare Chain sets off the snares within its radius", function()
		local hit =
			HunterSnare.chained(0, 0, { { x = 3, z = 0 }, { x = 20, z = 0 }, { x = 0, z = -7 } }, Snare.chainRadius)
		T.expect(#hit).toBe(2)
		T.expect(hit[1]).toBe(1)
		T.expect(hit[2]).toBe(3)
	end)
	T.it("Fortress: -20% damage within 6 m of your snares", function()
		T.expect(Snare.fortressRadius).toBe(6)
		local snares = { { x = 10, z = 0 } }
		T.expect(HunterSnare.near(5, 0, snares)).toBe(true)
		T.expect(HunterSnare.near(0, 0, snares)).toBe(false)
		T.expect(HunterSnare.fortressGuard(20, true)).toBe(20)
		T.expect(HunterSnare.fortressGuard(20, false)).toBe(0)
	end)
	T.it("Lure pulls from 6 m, Mobile Snares hold as long as Hunter's Snare", function()
		T.expect(Snare.lurePull).toBe(6)
		T.expect(Snare.mobileRadius > 0 and Snare.mobileLife > 0).toBe(true)
		T.expect(Snare.mobileBossSlow > 0).toBe(true)
	end)
end)

--!strict
-- drzewka 2.0 Mag, Runist: the pure rules of runes (Logic/Runes) and the data of the three Runist skills.

local Runes = require("../src/shared/Logic/Runes")
local SkillData = require("../src/shared/Data/Skills")
local T = require("./Test")

local RUNE = SkillData.RUNE

local function rune(id: number, x: number, z: number, radius: number, endsAt: number): Runes.Rune
	return { id = id, x = x, z = z, radius = radius, placedAt = 0, endsAt = endsAt }
end

T.describe("Runes: placing and fading", function()
	T.it("keeps at most the limit, pushing out the oldest", function()
		local list: { Runes.Rune } = {}
		for i = 1, RUNE.max do
			T.expect(#Runes.place(list, rune(i, 0, 0, 6, 20), Runes.limit(0))).toBe(0)
		end
		local out = Runes.place(list, rune(99, 0, 0, 6, 20), Runes.limit(0))
		T.expect(#out).toBe(1)
		T.expect(out[1].id).toBe(1)
		T.expect(#list).toBe(RUNE.max)
	end)

	T.it("Field Lord raises the limit, never lowers it", function()
		T.expect(Runes.limit(0)).toBe(RUNE.max)
		T.expect(Runes.limit(6)).toBe(6)
		T.expect(Runes.limit(1)).toBe(RUNE.max)
	end)

	T.it("expire takes only the ended runes, in order", function()
		local list = { rune(1, 0, 0, 6, 5), rune(2, 0, 0, 6, 20), rune(3, 0, 0, 6, 8) }
		local out = Runes.expire(list, 10)
		T.expect({ #out, out[1].id, out[2].id, #list, list[1].id }).toEqual({ 2, 1, 3, 1, 2 })
	end)

	T.it("radius grows with Rune Circle and Pen", function()
		T.expect(Runes.radius(6, 0)).toBe(6)
		T.expect(Runes.radius(6, 50)).toBe(9)
		T.expect(Runes.radius(8, 0, 2)).toBe(16)
	end)
end)

T.describe("Runes: Lone Warden, Rune Circle, gates", function()
	T.it("alone only with the node and no ally within the radius", function()
		T.expect(Runes.lone(40, nil, 30)).toBe(true)
		T.expect(Runes.lone(40, 45, 30)).toBe(true)
		T.expect(Runes.lone(40, 10, 30)).toBe(false)
		T.expect(Runes.lone(0, nil, 30)).toBe(false)
		T.expect(Runes.strength(true, 40)).toBe(1.4)
		T.expect(Runes.strength(false, 40)).toBe(1)
	end)

	T.it("control by element: fire fear, ice freeze, lightning a short stun", function()
		T.expect({ Runes.circleKind("fire"), Runes.circleKind("ice"), Runes.circleKind("lightning") }).toEqual({
			"fear",
			"freeze",
			"stun",
		})
		T.expect(Runes.circleDuration("ice", 2)).toBe(2)
		T.expect(Runes.circleDuration("lightning", 2)).toBe(RUNE.circleStun)
		T.expect(Runes.ready(1, 4, 3)).toBe(true)
		T.expect(Runes.ready(1, 3.5, 3)).toBe(false)
		T.expect(Runes.ready(nil, 10, 3)).toBe(false)
	end)

	T.it("once-per-gap gates", function()
		T.expect(Runes.off(nil, 5, 8)).toBe(true)
		T.expect(Runes.off(0, 5, 8)).toBe(false)
		T.expect(Runes.off(0, 8, 8)).toBe(true)
	end)
end)

T.describe("Runes: geometry", function()
	T.it("inside a rune (with a margin)", function()
		local r = rune(1, 0, 0, 6, 20)
		T.expect(Runes.inside(r, { x = 4, z = 4 })).toBe(true)
		T.expect(Runes.inside(r, { x = 6, z = 1 })).toBe(false)
		T.expect(Runes.inside(r, { x = 6, z = 1 }, 1)).toBe(true)
	end)

	T.it("Rune Web: pairs and the distance to a line", function()
		T.expect(#Runes.webPairs(1)).toBe(0)
		T.expect(#Runes.webPairs(3)).toBe(3)
		T.expect(#Runes.webPairs(6)).toBe(15)
		local a, b = { x = 0, z = 0 }, { x = 10, z = 0 }
		T.expect(Runes.segmentDistance(a, b, { x = 5, z = 1 })).toBe(1)
		T.expect(Runes.segmentDistance(a, b, { x = -3, z = 4 })).toBe(5) -- past the end: to the end point
	end)

	T.it("the cage puts an escaping enemy back inside its rim", function()
		local c = { x = 0, z = 0 }
		T.expect(Runes.cageClamp(c, 8, { x = 3, z = 0 })).toBe(nil)
		local back = Runes.cageClamp(c, 8, { x = 12, z = 0 }) :: Runes.Flat
		T.expect({ back.x, back.z }).toEqual({ 7, 0 })
	end)
end)

T.describe("Runes: shields and damage of the keystones", function()
	T.it("Woven Shields: alone x aloneMul, Warden x its hook", function()
		T.expect(Runes.shieldMul(false, 0)).toBe(1)
		T.expect(Runes.shieldMul(true, 0)).toBe(RUNE.aloneMul)
		T.expect(Runes.shieldMul(false, 2)).toBe(2)
	end)

	T.it("Warden always, Field Lord only on targets not under control", function()
		T.expect(Runes.damageMul(0, 0, false)).toBe(1)
		T.expect(Runes.damageMul(-35, 0, true)).toBe(0.65)
		T.expect(Runes.damageMul(0, -30, true)).toBe(1)
		T.expect(Runes.damageMul(0, -30, false)).toBe(0.7)
		T.expect(Runes.ccDuration(2, 50)).toBe(3)
	end)
end)

T.describe("Runes: the Runist's skills", function()
	T.it("three path skills of the runist with their unlock rows", function()
		local rows = { weaveRune = 10, wovenShields = 40, sealCage = 40 }
		for id, level in rows do
			local def = SkillData.get(id)
			T.expect({ id, def ~= nil }).toEqual({ id, true })
			if def then
				T.expect({ id, def.class, def.path, def.unlock }).toEqual({ id, "Mage", "runist", level })
			end
		end
		local weave = SkillData.get("weaveRune") :: any
		local cage = SkillData.get("sealCage") :: any
		local woven = SkillData.get("wovenShields") :: any
		T.expect({ weave.type, cage.type, cage.cage, woven.type, woven.values.allies }).toEqual({
			"rune",
			"rune",
			true,
			"shield",
			3,
		})
	end)
end)
